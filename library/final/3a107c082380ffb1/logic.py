def run(skill_state):
    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get("idle_machines", [])
            if str(machine).startswith("F")
        ]
    if not assignable_machines:
        return []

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

    if not ready_jobs:
        return []

    can_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event")
    time_gap = float("inf")
    if can_wait and next_event:
        time_gap = float(next_event.get("time_gap", 0.0))

    machines = list(assignable_machines)
    if time_gap <= 1.0 and len(machines) > 1:
        def machine_fastest(m):
            times = [
                float(job["machine_metrics"][m]["total_time"])
                for job in ready_jobs
                if m in job.get("machine_metrics", {})
            ]
            return min(times) if times else float("inf")
        machines.sort(key=lambda m: (machine_fastest(m), str(m)))

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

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

    for machine in machines:
        if machine in used_machines:
            continue
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue
        candidates.sort(
            key=lambda job: (
                float(job["machine_metrics"][machine]["total_time"]),
                *best_window(job),
                str(job["job_id"]),
            )
        )
        chosen_job = candidates[0]
        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions