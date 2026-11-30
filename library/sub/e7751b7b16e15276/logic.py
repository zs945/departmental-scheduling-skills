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
    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    for machine in assignable_machines:
        if machine in used_machines:
            continue
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue

        # Check if any candidate has negative slack -> switch to due-date driven branch
        has_negative_slack = any(
            (job.get("deadline_state") or {}).get("slack") is not None and (job.get("deadline_state") or {}).get("slack") < 0
            for job in candidates
        )
        if has_negative_slack:
            # Sort by urgency: smallest slack (most negative) first, then highest delay_rate, then total_time, then shortage
            candidates.sort(
                key=lambda job: (
                    float((job.get("deadline_state") or {}).get("slack") if (job.get("deadline_state") or {}).get("slack") is not None else float("inf")),
                    -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
                    float(job["machine_metrics"][machine]["total_time"]),
                    -int(job.get("downstream_shortage", 0)),
                    str(job["job_id"]),
                )
            )
        else:
            # Modified baseline: prioritize by slack (smaller slack first), then delay_rate, total_time, shortage
            candidates.sort(
                key=lambda job: (
                    float((job.get("deadline_state") or {}).get("slack") if (job.get("deadline_state") or {}).get("slack") is not None else float("inf")),
                    -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
                    float(job["machine_metrics"][machine]["total_time"]),
                    -int(job.get("downstream_shortage", 0)),
                    str(job["job_id"]),
                )
            )
        chosen_job = candidates[0]
        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions