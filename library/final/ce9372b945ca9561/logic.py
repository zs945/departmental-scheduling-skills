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

    def best_window(job):
        windows = job.get("order_windows", [])
        if not windows:
            return (float("inf"), 0.0, float("inf"), float("inf"))
        return min(
            (
                float(window.get("slack", float("inf"))),
                -float(window.get("delay_rate", 0.0)),
                int(window.get("other_product_units", 0)),
                int(window.get("product_units", 0)),
            )
            for window in windows
        )

    def get_priority_key(job, machine):
        slack, neg_delay_rate, _, _ = best_window(job)
        delay_rate = -neg_delay_rate
        total_time = float(job["machine_metrics"][machine]["total_time"])
        is_urgent = 0 if slack <= 0 else 1
        return (is_urgent, slack, -delay_rate, total_time, str(job["job_id"]))

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    can_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event", {})
    time_gap = next_event.get("time_gap", 0.0) if isinstance(next_event, dict) else 0.0

    for machine in assignable_machines:
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue

        should_wait = False
        if can_wait and time_gap > 0 and time_gap < 2.0:
            any_negative = any(best_window(job)[0] <= 0 for job in candidates)
            if not any_negative:
                max_total = max(
                    float(job["machine_metrics"][machine]["total_time"])
                    for job in candidates
                )
                threshold = max_total * 8 + time_gap
                all_slack_high = all(
                    best_window(job)[0] > threshold for job in candidates
                )
                if all_slack_high:
                    is_last = (machine == assignable_machines[-1])
                    if not (is_last and not actions):
                        should_wait = True
        if should_wait:
            continue

        candidates.sort(key=lambda job: get_priority_key(job, machine))
        chosen_job = candidates[0]
        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    if not actions and ready_jobs:
        for machine in assignable_machines:
            fallback_candidates = [
                job for job in ready_jobs
                if machine in job.get("machine_metrics", {})
            ]
            if fallback_candidates:
                fallback_candidates.sort(key=lambda job: get_priority_key(job, machine))
                chosen = fallback_candidates[0]
                actions.append({"machine": machine, "job_id": chosen["job_id"]})
                break

    return actions