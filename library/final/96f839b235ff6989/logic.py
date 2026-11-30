def run(skill_state):
    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [machine for machine in skill_state.get("idle_machines", []) if str(machine).startswith("F")]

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

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    current_time = float(skill_state.get("current_time", 0.0))
    can_strategically_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event", None)

    def get_min_other_units(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        return min(int(w.get("other_product_units", 0)) for w in windows)

    def get_min_slack(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        return min(float(w.get("slack", float("inf"))) for w in windows)

    def get_max_delay_rate(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("-inf")
        return max(float(w.get("delay_rate", 0.0)) for w in windows)

    def get_min_product_units(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        return min(int(w.get("product_units", 0)) for w in windows)

    for machine in assignable_machines:
        if machine in used_machines:
            continue
        candidates = [job for job in pending_jobs if machine in job.get("machine_metrics", {})]
        if not candidates:
            continue

        candidates.sort(
            key=lambda job: (
                get_min_other_units(job),
                float(job["machine_metrics"][machine]["total_time"]),
                get_min_slack(job),
                -get_max_delay_rate(job),
                get_min_product_units(job),
                str(job["job_id"]),
            )
        )
        chosen_job = candidates[0]

        if can_strategically_wait and next_event:
            next_event_time = next_event.get("time")
            time_gap = next_event.get("time_gap")
            if next_event_time is not None and time_gap is not None:
                total_time = chosen_job["machine_metrics"][machine]["total_time"]
                completion_time = current_time + total_time
                min_other = get_min_other_units(chosen_job)
                min_slack = get_min_slack(chosen_job)
                if min_other > 0 and completion_time > next_event_time and min_slack > time_gap:
                    continue

        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions
