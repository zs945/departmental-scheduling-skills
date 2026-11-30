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
    time_gap = float(next_event.get("time_gap", 0.0) or 0.0)
    current_time = float(skill_state.get("current_time", 0.0))

    any_shortage = False
    slack_min = float('inf')
    max_total_time = 0.0
    for job in ready_jobs:
        if job.get("downstream_shortage", 0) > 0:
            any_shortage = True
        ds = job.get("deadline_state")
        if ds and ds.get("slack") is not None:
            slack_min = min(slack_min, float(ds["slack"]))
        for m, metric in job.get("machine_metrics", {}).items():
            if m in assignable_machines:
                max_total_time = max(max_total_time, metric["total_time"])

    do_partial_wait = False
    if not any_shortage and can_wait and time_gap > 0 and len(assignable_machines) > 1 and slack_min != float('inf'):
        safety_margin = max(5.0, max_total_time * 0.5)
        if (slack_min - current_time - max_total_time > safety_margin) and (time_gap < max_total_time * 0.2):
            do_partial_wait = True

    if do_partial_wait:
        best_machine = None
        best_job = None
        best_total = float('inf')
        for machine in assignable_machines:
            for job in ready_jobs:
                metrics = job.get("machine_metrics", {}).get(machine)
                if metrics:
                    t = metrics["total_time"]
                    if t < best_total:
                        best_total = t
                        best_machine = machine
                        best_job = job
        if best_machine and best_job:
            actions = [{"machine": best_machine, "job_id": best_job["job_id"]}]
        else:
            actions = []
    else:
        actions = []
        pending_jobs = list(ready_jobs)
        used_machines = set()
        used_jobs = set()

        for machine in assignable_machines:
            if machine in used_machines:
                continue
            candidates = [
                j for j in pending_jobs
                if machine in j.get("machine_metrics", {})
            ]
            if not candidates:
                continue

            def urgency_key(job):
                short = 0 if job.get("downstream_shortage", 0) > 0 else 1
                ds = job.get("deadline_state") or {}
                slack = float(ds.get("slack") if ds.get("slack") is not None else float('inf'))
                total = float(job["machine_metrics"][machine]["total_time"])
                delay_rate = float(ds.get("delay_rate", 0.0))
                return (short, slack, total, -delay_rate, str(job["job_id"]))
            candidates.sort(key=urgency_key)
            chosen = candidates[0]
            actions.append({"machine": machine, "job_id": chosen["job_id"]})
            used_machines.add(machine)
            used_jobs.add(chosen["job_id"])
            pending_jobs = [j for j in pending_jobs if j["job_id"] not in used_jobs]

    return actions