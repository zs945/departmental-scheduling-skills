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

    def is_critical_tail(job):
        windows = job.get('order_windows', [])
        for w in windows:
            if w.get('product_units', 0) == 1 and w.get('other_product_unready_units', 0) == 0:
                return True
        return False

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

    actions = []
    used_machines = set()
    used_jobs = set()

    if keep_fast:
        critical_jobs = [j for j in ready_jobs if is_critical_tail(j)]
        non_critical_jobs = [j for j in ready_jobs if not is_critical_tail(j)]

        if not critical_jobs and time_gap_for_wait < 2.0:
            return []

        critical_jobs.sort(key=lambda j: (min_slack(j), str(j['job_id'])))
        for job in critical_jobs:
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

        non_critical_jobs.sort(key=lambda j: (-min_slack(j), str(j['job_id'])))
        for job in non_critical_jobs:
            avail = [
                m for m in machines
                if m not in used_machines and m in job.get('machine_metrics', {})
            ]
            if not avail:
                continue
            chosen = max(avail, key=lambda m: float(job['machine_metrics'][m]['total_time']))
            actions.append({'machine': chosen, 'job_id': job['job_id']})
            used_machines.add(chosen)
            used_jobs.add(job['job_id'])
    else:
        order = sorted(
            ready_jobs,
            key=lambda j: (min_slack(j), 0 if is_critical_tail(j) else 1, str(j['job_id']))
        )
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