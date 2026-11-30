def run(skill_state):
    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get("idle_machines", [])
            if str(machine).startswith("D")
        ]

    ready_jobs = []
    for raw_job in skill_state.get("ready_jobs", []):
        if "assignable_machines" not in skill_state and int(raw_job.get("op_type", -1)) != 1:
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

    can_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event", {})
    time_gap = next_event.get("time_gap", 0.0) if isinstance(next_event, dict) else 0.0

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    def get_slack(job):
        ds = job.get("deadline_state") or {}
        slack = ds.get("slack")
        if slack is None:
            return float('inf')
        return float(slack)

    for idx, machine in enumerate(assignable_machines):
        if machine in used_machines:
            continue
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue

        is_last_machine = (idx == len(assignable_machines) - 1)
        should_dispatch = True

        if can_wait and time_gap > 0:
            emergency_exists = any(
                job.get("downstream_shortage", 0) > 0 or get_slack(job) <= time_gap + 2.0
                for job in candidates
            )
            if not emergency_exists:
                if not is_last_machine or actions:
                    should_dispatch = False

        if should_dispatch:
            candidates.sort(
                key=lambda job: (
                    get_slack(job),
                    -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
                    float(job["machine_metrics"][machine]["total_time"]),
                    str(job["job_id"]),
                )
            )
            chosen_job = candidates[0]
            actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
            used_machines.add(machine)
            used_jobs.add(chosen_job["job_id"])
            pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    if not actions and ready_jobs and assignable_machines:
        fallback_machine = assignable_machines[0]
        fallback_candidates = [
            job for job in ready_jobs
            if fallback_machine in job.get("machine_metrics", {})
        ]
        if fallback_candidates:
            fallback_candidates.sort(
                key=lambda job: (
                    get_slack(job),
                    -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
                    float(job["machine_metrics"][fallback_machine]["total_time"]),
                    str(job["job_id"]),
                )
            )
            chosen = fallback_candidates[0]
            actions.append({"machine": fallback_machine, "job_id": chosen["job_id"]})

    return actions