def run(skill_state):
    assignable_machines = skill_state.get('assignable_machines')
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get('idle_machines', [])
            if str(machine).startswith('F')
        ]
    if not assignable_machines:
        return []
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
    if not ready_jobs:
        return []
    can_wait = skill_state.get('can_strategically_wait', False)
    next_event = skill_state.get('next_event') if can_wait else None

    def min_slack(job):
        windows = job.get('order_windows', [])
        if not windows:
            return float('inf')
        return min(float(w.get('slack', float('inf'))) for w in windows)

    machines = list(assignable_machines)
    num_machines = len(machines)
    num_jobs = len(ready_jobs)

    keep_fast = False
    time_gap_for_wait = 0.0
    if num_machines > num_jobs and next_event is not None:
        res_scope = str(next_event.get('resource_scope', ''))
        ev_type = str(next_event.get('event_type', ''))
        if res_scope == 'sub' or ev_type == 'Part_Arrival':
            try:
                time_gap = float(next_event.get('time_gap', 0.0))
            except (TypeError, ValueError):
                time_gap = 0.0
            if time_gap < 0.0:
                time_gap = 0.0
            safe = True
            for job in ready_jobs:
                slack = min_slack(job)
                if slack == float('inf'):
                    safe = False
                    break
                worst_tt = max(
                    float(metrics.get('total_time', float('inf')))
                    for metrics in job.get('machine_metrics', {}).values()
                )
                if worst_tt == float('inf'):
                    safe = False
                    break
                if slack < time_gap + worst_tt + 1.0:
                    safe = False
                    break
            keep_fast = safe
            time_gap_for_wait = time_gap

    # 短暂等待分支：极短间隔且安全时返回空
    if keep_fast and time_gap_for_wait < 2.0:
        return []

    actions = []
    used_machines = set()
    used_jobs = set()

    if keep_fast:
        # Fast-retention: 优先利用零换模机会，若无则回退至最慢机器分配
        order = sorted(ready_jobs, key=lambda j: (-min_slack(j), str(j['job_id'])))
        for job in order:
            avail = [
                m for m in machines
                if m not in used_machines and m in job.get('machine_metrics', {})
            ]
            if not avail:
                continue
            # 查找setup_time为0.0的可用机器
            zero_setup_machines = [
                m for m in avail
                if job['machine_metrics'][m].get('setup_time', 0.0) == 0.0
            ]
            if zero_setup_machines:
                # 存在零换模机器，选择其中总时间最小的（最快零换模机器）
                chosen = min(zero_setup_machines, key=lambda m: float(job['machine_metrics'][m]['total_time']))
            else:
                # 无零换模机器，沿用原逻辑：选择总时间最大的机器（保留快速机器）
                chosen = max(avail, key=lambda m: float(job['machine_metrics'][m]['total_time']))
            actions.append({'machine': chosen, 'job_id': job['job_id']})
            used_machines.add(chosen)
            used_jobs.add(job['job_id'])
    else:
        # Urgency-first: 任务按紧急度排序，分配至总时间最小机器（不改动）
        order = sorted(ready_jobs, key=lambda j: (min_slack(j), str(j['job_id'])))
        for job in order:
            avail = [
                m for m in machines
                if m not in used_machines and m in job.get('machine_metrics', {})
            ]
            if not avail:
                continue
            chosen = min(avail, key=lambda m: float(job['machine_metrics'][m]['total_time']))
            actions.append({'machine': chosen, 'job_id': job['job_id']})
            used_machines.add(chosen)
            used_jobs.add(job['job_id'])

    return actions