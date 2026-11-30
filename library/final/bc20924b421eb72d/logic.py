def run(skill_state):
    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get("idle_machines", [])
            if str(machine).startswith("F")
        ]

    ready_jobs = []
    for raw_job in skill_state.get("ready_jobs", []):
        if "assignable_machines" not in skill_state and int(raw_job.get("op_type", -1)) != 2:
            continue
        job = dict(raw_job)
        if "machine_metrics" not in job:
            options = list(job.get("machine_options", []))
            times = list(job.get("processing_times", []))
            job["machine_metrics"] = {
                machine: {
                    "processing_time": float(times[index]),
                    "setup_time": 0.0,
                    "total_time": float(times[index]),
                }
                for index, machine in enumerate(options)
                if index < len(times)
            }
        ready_jobs.append(job)

    current_time = skill_state.get("current_time", 0.0)
    can_strategically_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event") or {}
    time_gap = next_event.get("time_gap") if can_strategically_wait else None

    actions = []
    pending_jobs = list(ready_jobs)
    used_jobs = set()

    SAFETY_MARGIN = 5.0

    for machine in assignable_machines:
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue

        job_info = []
        urgent_exists = False
        for job in candidates:
            metrics = job["machine_metrics"][machine]
            total_time = metrics["total_time"]
            windows = job.get("order_windows", [])
            min_slack = float('inf')
            max_delay_rate = 0.0
            is_urgent = False
            for w in windows:
                slack = w.get("slack")
                if slack is None:
                    slack = float('inf')
                delay_rate = float(w.get("delay_rate", 0.0))
                if slack < min_slack:
                    min_slack = slack
                if delay_rate > max_delay_rate:
                    max_delay_rate = delay_rate
                threshold = total_time + (time_gap if time_gap is not None else 0) + SAFETY_MARGIN
                if slack <= threshold:
                    is_urgent = True
            if is_urgent:
                urgent_exists = True
            weight = 1.0 + max_delay_rate / 100.0
            weighted_time = total_time / weight
            job_info.append((job, is_urgent, weighted_time, min_slack, total_time))

        job_info.sort(key=lambda x: (0 if x[1] else 1, x[2], x[3], x[4]))

        assign_now = True
        if not urgent_exists and can_strategically_wait and time_gap is not None:
            min_total_time = min(job["machine_metrics"][machine]["total_time"] for job in candidates)
            if time_gap < min_total_time:
                all_safe = True
                for job in candidates:
                    min_sl = min((w.get("slack", float('inf')) for w in job.get("order_windows", [])), default=float('inf'))
                    if min_sl < time_gap + SAFETY_MARGIN:
                        all_safe = False
                        break
                if all_safe:
                    assign_now = False

        if not assign_now:
            continue

        chosen_job = job_info[0][0]
        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions