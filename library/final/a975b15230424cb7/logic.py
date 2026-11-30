def run(skill_state):
    assignable_machines = skill_state.get('assignable_machines')
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get('idle_machines', [])
            if str(machine).startswith('F')
        ]

    ready_jobs = []
    for raw_job in skill_state.get('ready_jobs', []):
        if 'assignable_machines' not in skill_state and int(raw_job.get('op_type', -1)) != 2:
            continue
        job = dict(raw_job)
        if 'machine_metrics' not in job:
            options = list(job.get('machine_options', []))
            times = list(job.get('processing_times', []))
            job['machine_metrics'] = {
                machine: {
                    'processing_time': float(times[index]),
                    'setup_time': 0.0,
                    'total_time': float(times[index]),
                }
                for index, machine in enumerate(options)
                if index < len(times)
            }
        ready_jobs.append(job)

    current_time = skill_state.get('current_time', 0.0)
    can_wait = skill_state.get('can_strategically_wait', False)
    next_event = skill_state.get('next_event') or {}
    time_gap = next_event.get('time_gap') if can_wait else None

    SAFETY_MARGIN = 5.0
    CRITICAL_OTHER_UNITS = 2

    # --------------------- 辅助函数：计算紧迫指数（加大 other_product_units 惩罚） ---------------------
    def calc_urgency(job, machine):
        total_time = job['machine_metrics'][machine]['total_time']
        windows = job.get('order_windows', [])
        if not windows:
            return 0.0
        best = 0.0
        for w in windows:
            slack = max(1e-6, float(w.get('slack', 1e-6)))
            dr = float(w.get('delay_rate', 0.0))
            opu = int(w.get('other_product_units', 0)) + 1
            # 加大 other_product_units 的影响，平方
            u = (dr + 1.0) / (slack * total_time * opu * opu)
            if u > best:
                best = u
        return best

    # ------------ 收集每台机器可执行的候选任务 ------------
    machine_candidates = {}
    for machine in assignable_machines:
        cands = [job for job in ready_jobs if machine in job.get('machine_metrics', {})]
        if cands:
            machine_candidates[machine] = cands

    if not machine_candidates:
        return []

    # ------------ 区分紧急与非紧急机器 ------------
    urgent_machines = []
    nonurgent_machines = []
    for machine, cands in machine_candidates.items():
        urgent = False
        for job in cands:
            total_time = job['machine_metrics'][machine]['total_time']
            windows = job.get('order_windows', [])
            for w in windows:
                slack = float(w.get('slack', float('inf')))
                opu = int(w.get('other_product_units', 0))
                slack_threshold = total_time + (time_gap if time_gap is not None else 0) + SAFETY_MARGIN
                if slack < slack_threshold or opu <= CRITICAL_OTHER_UNITS:
                    urgent = True
                    break
            if urgent:
                break
        if urgent:
            urgent_machines.append(machine)
        else:
            nonurgent_machines.append(machine)

    # ------------ 非紧急机器的前瞻保留调度（改进版） ------------
    dispatch_machines = list(urgent_machines)

    if nonurgent_machines and can_wait and time_gap is not None:
        # 计算非紧急机器上所有候选的最大紧迫度
        max_urgs = []
        for m in nonurgent_machines:
            m_max = max(calc_urgency(job, m) for job in machine_candidates[m])
            max_urgs.append(m_max)
        global_max_urg = max(max_urgs) if max_urgs else 0.0
        # 动态阈值：最高的 20%，至少 1e-6
        urgency_threshold = max(global_max_urg * 0.2, 1e-6)

        for m in nonurgent_machines:
            min_total = min(job['machine_metrics'][m]['total_time'] for job in machine_candidates[m])
            if min_total > time_gap:
                # 可等待
                m_max = max(calc_urgency(job, m) for job in machine_candidates[m])
                if m_max < urgency_threshold:
                    # 紧迫度过低，让该机器等待
                    continue
                else:
                    dispatch_machines.append(m)
            else:
                # min_total <= time_gap，立即派工
                dispatch_machines.append(m)
    else:
        # 不能等待或不存在下一事件，所有非紧急机器立即派工
        dispatch_machines.extend(nonurgent_machines)

    # ------------ 为必须派工的机器进行加权贪心分配 ------------
    actions = []
    used_machines = set()
    used_jobs = set()
    pairs = []
    for machine in dispatch_machines:
        for job in machine_candidates[machine]:
            pairs.append((machine, job, calc_urgency(job, machine)))
    # 按紧迫指数降序排序
    pairs.sort(key=lambda x: x[2], reverse=True)
    for machine, job, _ in pairs:
        if machine not in used_machines and job['job_id'] not in used_jobs:
            actions.append({'machine': machine, 'job_id': job['job_id']})
            used_machines.add(machine)
            used_jobs.add(job['job_id'])

    return actions