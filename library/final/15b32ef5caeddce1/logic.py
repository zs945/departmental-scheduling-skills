def run(skill_state):
    assignable_machines = skill_state['assignable_machines']
    ready_jobs = skill_state['ready_jobs']
    actions = []
    used_machines = set()
    used_jobs = set()
    # 每个job的最小紧急slack和相关信息
    job_info = []
    for job in ready_jobs:
        windows = job.get('order_windows', [])
        if not windows:
            min_slack = float('inf')
            min_delay_rate = 0.0
        else:
            # 取slack最小的窗口作为代表，若平局取delay_rate最大的
            sorted_windows = sorted(windows, key=lambda w: (float(w.get('slack', float('inf'))), -float(w.get('delay_rate', 0.0))))
            best_win = sorted_windows[0]
            min_slack = float(best_win.get('slack', float('inf')))
            min_delay_rate = float(best_win.get('delay_rate', 0.0))
        metrics = job.get('machine_metrics', {})
        job_info.append({
            'job': job,
            'min_slack': min_slack,
            'min_delay_rate': min_delay_rate,
            'job_id': str(job['job_id']),
            'machine_metrics': metrics
        })
    
    # 主循环：每次分配一个任务
    while True:
        # 筛选出仍有可用机器的候选任务
        candidates = []
        for info in job_info:
            if info['job_id'] in used_jobs:
                continue
            # 检查是否存在至少一台可用机器
            for m in assignable_machines:
                if m not in used_machines and m in info['machine_metrics']:
                    candidates.append(info)
                    break
        if not candidates:
            break
        
        # 按最小slack升序排优先级（最紧急优先），slack相同时delay_rate高者优先
        candidates.sort(key=lambda x: (x['min_slack'], -x['min_delay_rate']))
        chosen_info = candidates[0]
        job = chosen_info['job']
        
        # 为该任务选择最优机器
        available_machines = [m for m in assignable_machines if m not in used_machines and m in job['machine_metrics']]
        # 获取订单窗口（用于松弛判断）
        windows = job.get('order_windows', [])
        
        # 分类机器：机会机器（满足任一窗口 slack - total_time >= 18）
        opport_machines = []
        normal_machines = []
        for m in available_machines:
            total = float(job['machine_metrics'][m]['total_time'])
            is_opport = False
            if windows:
                for w in windows:
                    slack = float(w.get('slack', float('inf')))
                    if slack - total >= 18:
                        is_opport = True
                        break
            if is_opport:
                opport_machines.append((m, total))
            else:
                normal_machines.append((m, total))
        
        if opport_machines:
            # 选择机会机器中total_time最小的
            opport_machines.sort(key=lambda x: x[1])
            chosen_m = opport_machines[0][0]
        else:
            # 没有机会机器，选total_time最小的，平局时按窗紧急度打破
            if not normal_machines:
                continue  # 理论上不会发生
            normal_machines.sort(key=lambda x: x[1])
            chosen_m = normal_machines[0][0]
        
        actions.append({'machine': chosen_m, 'job_id': chosen_info['job_id']})
        used_machines.add(chosen_m)
        used_jobs.add(chosen_info['job_id'])
    
    return actions
