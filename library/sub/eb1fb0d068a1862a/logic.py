"""The current same-family strategy, reading explicit department facts."""


def job_key(job):
    return job['product_type'], str(job['op_id'])


def run(state):
    jobs = state['ready_jobs']
    statuses = state['machine_status']
    now = state['current_time']
    held = set()
    for job in jobs:
        p, op_id = job_key(job)
        durations = job['eligible_processing_times']
        active = [(machine, status) for machine, status in statuses.items()
            if machine in durations and status['is_busy'] and not status['waiting_to_unload']
            and status['last_job'] is not None and job_key(status['last_job']) == (p, op_id)]
        if not active:
            continue
        demands = [order for order in sorted(state['order_progress'], key=lambda row:(row['due_date'], row['order_id']))
            for _ in range(order['remaining_quantities'][p])]
        ready_same = sorted((other for other in jobs if job_key(other) == (p, op_id)), key=lambda row:row['job_id'])
        rank = len(active) + next(i for i, other in enumerate(ready_same) if other['job_id'] == job['job_id'])
        if rank >= len(demands):
            continue
        order = demands[rank]
        immediate = min(job['machine_metrics'].values(), key=lambda value:(value['total_time'], value['setup_time']))
        warm_finish = min(status['remaining_processing_time'] + durations[machine] for machine, status in active)
        if (warm_finish-immediate['total_time'] <= immediate['setup_time']
                and now+warm_finish+job['downstream_min_processing_time']+order['minimum_delivery_time'] <= order['due_date']):
            held.add(job['job_id'])
    pairs = sorted((metric['total_time'], metric['setup_time'], machine, job['job_id'])
        for job in jobs if job['job_id'] not in held for machine, metric in job['machine_metrics'].items())
    output = []
    used_machines = set()
    used_jobs = set()
    for _, _, machine, job_id in pairs:
        if machine in used_machines or job_id in used_jobs:
            continue
        output.append(dict(machine=machine, job_id=job_id))
        used_machines.add(machine)
        used_jobs.add(job_id)
    return output
