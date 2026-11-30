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

    def get_effective_slack(job):
        windows = job.get('order_windows', [])
        if not windows:
            return float('inf')
        # pick the minimum slack window (most urgent order)
        w = min(windows, key=lambda w: float(w.get('slack', float('inf'))))
        slack = float(w.get('slack', float('inf')))
        if slack == float('inf'):
            return float('inf')
        product_units = float(w.get('product_units', 0))
        other_product_units = float(w.get('other_product_units', 0))
        same_ready = float(w.get('same_product_ready_units', 0))
        other_ready = float(w.get('other_product_ready_units', 0))
        total_units = product_units + other_product_units
        if total_units <= 0:
            return slack
        completion_ratio = (same_ready + other_ready) / total_units
        # apply a penalty for low completion ratio: larger penalty -> larger effective slack -> less urgent
        penalty_factor = 2.0
        return slack * (1.0 + penalty_factor * (1.0 - completion_ratio))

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

    # New short-wait block: if we can safely wait a very short time, do nothing
    if keep_fast and time_gap_for_wait < 2.0:
        return []

    actions = []
    used_machines = set()
    used_jobs = set()

    if keep_fast:
        # Order by effective slack (smallest first = most urgent considering order completeness)
        ordered_jobs = sorted(ready_jobs, key=lambda j: (get_effective_slack(j), str(j['job_id'])))
        for job in ordered_jobs:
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
    else:
        # Urgency-first: assign most urgent jobs to fastest machines (original baseline)
        ordered_jobs = sorted(ready_jobs, key=lambda j: (min_slack(j), str(j['job_id'])))
        for job in ordered_jobs:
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
