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
    available_machines = list(assignable_machines)

    # Initialize machine load trackers (accumulated processing_time)
    machine_load = {m: 0.0 for m in available_machines}

    while available_machines and pending_jobs:
        candidate_pairs = []
        for machine in available_machines:
            for job in pending_jobs:
                metrics = job.get("machine_metrics", {})
                if machine in metrics:
                    candidate_pairs.append((machine, job))

        if not candidate_pairs:
            break

        # New composite priority: urgency weighted by delay_rate, batch bonus, machine load
        def sort_key(pair):
            machine, job = pair
            metrics = job["machine_metrics"][machine]
            total_time = float(metrics["total_time"])
            setup_time = float(metrics.get("setup_time", 0.0))
            processing_time = float(metrics["processing_time"])
            slack_val = (job.get("deadline_state") or {}).get("slack")
            if slack_val is None:
                slack_val = float("inf")
            else:
                slack_val = float(slack_val)
            delay_rate = float((job.get("deadline_state") or {}).get("delay_rate", 0.0))
            downstream_shortage = int(job.get("downstream_shortage", 0))

            # Urgency score: negative slack weighted by delay_rate; else 0
            if slack_val < 0:
                urgency = -slack_val * delay_rate
            elif downstream_shortage > 0 and slack_val < total_time:
                # missing parts and slack less than processing time: moderate urgency
                urgency = delay_rate * 0.5  # half weight
            else:
                urgency = 0.0

            batch_bonus = 1 if setup_time == 0.0 else 0  # prefer same-type to avoid changeover
            load = machine_load.get(machine, 0.0)

            # Primary: highest urgency first, then batch_bonus, then total_time, then load, then tie-breakers
            return (
                -urgency,
                -batch_bonus,
                total_time,
                load,
                slack_val,
                -delay_rate,
                -downstream_shortage,
                str(job["job_id"]),
                machine
            )

        candidate_pairs.sort(key=sort_key)
        best_machine, best_job = candidate_pairs[0]

        actions.append({"machine": best_machine, "job_id": best_job["job_id"]})
        available_machines.remove(best_machine)
        pending_jobs = [job for job in pending_jobs if job["job_id"] != best_job["job_id"]]
        # update machine load
        machine_load[best_machine] += float(best_job["machine_metrics"][best_machine]["processing_time"])

    return actions
