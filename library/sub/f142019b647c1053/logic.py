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
    time_gap = next_event.get("time_gap", 0) if next_event else float('inf')

    actions = []
    avail_machines = list(assignable_machines)
    pending_jobs = list(ready_jobs)

    def is_urgent(job):
        if job.get("downstream_shortage", 0) > 0:
            return True
        min_tt = min(info["total_time"] for info in job.get("machine_metrics", {}).values())
        slack = (job.get("deadline_state") or {}).get("slack")
        if slack is not None and slack - min_tt < 0:
            return True
        return False

    has_urgent = any(is_urgent(j) for j in pending_jobs)

    if has_urgent or len(pending_jobs) >= len(avail_machines):
        def job_sort_key(job):
            shortage = -int(job.get("downstream_shortage", 0))
            min_tt = min(info["total_time"] for info in job.get("machine_metrics", {}).values())
            slack = (job.get("deadline_state") or {}).get("slack")
            delay_rate = (job.get("deadline_state") or {}).get("delay_rate", 0)
            return (shortage, slack if slack is not None else float('inf'), -min_tt, -delay_rate)
        sorted_jobs = sorted(pending_jobs, key=job_sort_key)
        for job in sorted_jobs:
            candidates = [m for m in avail_machines if m in job.get("machine_metrics", {})]
            if not candidates:
                continue
            best_m = min(candidates, key=lambda m: job["machine_metrics"][m]["total_time"])
            actions.append({"machine": best_m, "job_id": job["job_id"]})
            avail_machines.remove(best_m)
    else:
        if (len(pending_jobs) < len(avail_machines) and can_wait 
            and next_event.get("event_type") == "Part_Arrival" 
            and time_gap < 0.5):
            all_safe = True
            for job in pending_jobs:
                min_tt = min(info["total_time"] for info in job.get("machine_metrics", {}).values())
                slack = (job.get("deadline_state") or {}).get("slack", float('inf'))
                if slack - min_tt < time_gap + 10.0:
                    all_safe = False
                    break
            if all_safe:
                return []

        def min_total_time(job):
            return min(info["total_time"] for info in job.get("machine_metrics", {}).values())
        sorted_jobs = sorted(pending_jobs, key=min_total_time, reverse=True)
        for job in sorted_jobs:
            candidates = [m for m in avail_machines if m in job.get("machine_metrics", {})]
            if not candidates:
                continue
            candidates_sorted = sorted(candidates, key=lambda m: job["machine_metrics"][m]["total_time"])
            idx = min(2, len(candidates_sorted)-1)
            chosen_m = candidates_sorted[idx]
            actions.append({"machine": chosen_m, "job_id": job["job_id"]})
            avail_machines.remove(chosen_m)

    return actions