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
    next_event = skill_state.get("next_event")
    dispatch_jobs = list(ready_jobs)

    if can_wait and next_event is not None:
        time_gap = next_event.get("time_gap", 0)
        if time_gap > 0:
            all_machines_long_jobs = True
            for machine in assignable_machines:
                min_total_time = float('inf')
                for job in ready_jobs:
                    metrics = job.get("machine_metrics", {})
                    if machine in metrics:
                        total_time = float(metrics[machine]["total_time"])
                        if total_time < min_total_time:
                            min_total_time = total_time
                if min_total_time <= time_gap:
                    all_machines_long_jobs = False
                    break
            min_slack = float('inf')
            for job in ready_jobs:
                deadline_state = job.get("deadline_state") or {}
                slack = deadline_state.get("slack")
                if slack is not None:
                    slack = float(slack)
                    if slack < min_slack:
                        min_slack = slack
            safe_slack = (min_slack > time_gap) if min_slack != float('inf') else True

            if all_machines_long_jobs and safe_slack and time_gap > 3.0:
                return []
            elif min_slack <= time_gap or time_gap < 0.5:
                pass
            else:
                dispatchable = []
                for job in ready_jobs:
                    should = False
                    metrics = job.get("machine_metrics", {})
                    deadline_state = job.get("deadline_state") or {}
                    slack = float(deadline_state.get("slack", float('inf')))
                    for m in assignable_machines:
                        if m in metrics:
                            met = metrics[m]
                            if met["setup_time"] <= met["processing_time"] or slack <= time_gap * 1.5:
                                should = True
                                break
                    if should:
                        dispatchable.append(job)
                if not dispatchable:
                    return []
                dispatch_jobs = dispatchable

    for job in dispatch_jobs:
        deadline_state = job.get("deadline_state") or {}
        slack = deadline_state.get("slack")
        if slack is None:
            slack = float('inf')
        else:
            slack = float(slack)
        metrics = job.get("machine_metrics", {})
        min_proc = float('inf')
        for m_data in metrics.values():
            proc = float(m_data["processing_time"])
            if proc < min_proc:
                min_proc = proc
        if min_proc == float('inf'):
            job["_ratio"] = float('inf')
        else:
            job["_ratio"] = slack / min_proc

    dispatch_jobs.sort(
        key=lambda j: (
            j["_ratio"],
            -int(j.get("downstream_shortage", 0)),
            -float((j.get("deadline_state") or {}).get("delay_rate", 0.0)),
            str(j["job_id"]),
        )
    )

    actions = []
    used_machines = set()
    used_jobs = set()

    for job in dispatch_jobs:
        if job["job_id"] in used_jobs:
            continue
        best_machine = None
        best_total_time = float('inf')
        best_proc_time = float('inf')
        metrics = job.get("machine_metrics", {})
        for machine, mdata in metrics.items():
            if machine in used_machines or machine not in assignable_machines:
                continue
            total_time = float(mdata["total_time"])
            proc_time = float(mdata["processing_time"])
            if total_time < best_total_time or (total_time == best_total_time and proc_time < best_proc_time):
                best_total_time = total_time
                best_proc_time = proc_time
                best_machine = machine
        if best_machine is not None:
            actions.append({"machine": best_machine, "job_id": job["job_id"]})
            used_machines.add(best_machine)
            used_jobs.add(job["job_id"])

    return actions