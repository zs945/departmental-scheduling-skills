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
    next_event = skill_state.get("next_event") if can_wait else None

    # ===== New strategic wait for the single non-critical task case =====
    if (
        can_wait
        and next_event is not None
        and len(assignable_machines) == 1
        and len(ready_jobs) == 1
    ):
        machine = assignable_machines[0]
        job = ready_jobs[0]
        metrics = job.get("machine_metrics", {})
        if machine in metrics:
            try:
                total_time = float(metrics[machine].get("total_time"))
                setup_time = float(metrics[machine].get("setup_time", 0.0))
            except (TypeError, ValueError):
                total_time = float("inf")
                setup_time = 0.0
            if total_time != float("inf") and setup_time > 0.0:
                ds_state = job.get("deadline_state") or {}
                slack = ds_state.get("slack")
                shortage = int(job.get("downstream_shortage", 0))
                if shortage == 0 and slack is not None:
                    try:
                        slack = float(slack)
                    except (TypeError, ValueError):
                        slack = None
                    if slack is not None:
                        try:
                            gap = float(next_event.get("time_gap", 0.0))
                        except (TypeError, ValueError):
                            gap = 0.0
                        if gap > 0.0 and total_time > gap and slack > gap + total_time + 1.0:
                            return []

    actions = []
    used_machines = set()
    used_jobs = set()

    for machine in assignable_machines:
        if machine in used_machines:
            continue
        candidates = [
            job for job in ready_jobs
            if machine in job.get("machine_metrics", {}) and job["job_id"] not in used_jobs
        ]
        if not candidates:
            continue

        scored_candidates = []
        for job in candidates:
            total_time = job["machine_metrics"][machine]["total_time"]
            setup_time = job["machine_metrics"][machine].get("setup_time", 0.0)
            ds_state = job.get("deadline_state") or {}
            slack = ds_state.get("slack")
            if slack is None:
                slack = float("inf")
            urgency_factor = 0.0 if slack == float("inf") else 1.0 / (slack + 1.0)
            downstream_shortage = job.get("downstream_shortage", 0)
            downstream_bonus = 1.0 if downstream_shortage > 0 else 0.0
            score = urgency_factor / (1.0 + total_time) + downstream_bonus
            scored_candidates.append((score, setup_time, total_time, job))

        scored_candidates.sort(key=lambda x: (-x[0], x[1], x[2], x[3]["job_id"]))
        best_score, best_setup, best_total, chosen_job = scored_candidates[0]

        # ===== New: avoid zero-setup overproduction when immediate shortage exists =====
        if can_wait and next_event:
            if best_setup == 0 and chosen_job.get("downstream_shortage", 0) == 0:
                # check if any other candidate has positive downstream shortage
                has_shortage_candidate = any(
                    cand_job.get("downstream_shortage", 0) > 0
                    for _, _, _, cand_job in scored_candidates[1:]
                )
                if has_shortage_candidate:
                    ds_state = chosen_job.get("deadline_state") or {}
                    slack = ds_state.get("slack")
                    if slack is not None:
                        slack = float(slack)
                        gap = float(next_event.get("time_gap", 0.0))
                        if slack > gap + best_total + 1.0:
                            # replace with the best candidate that has positive shortage
                            shortage_candidates = [
                                (s, st, tt, j) for s, st, tt, j in scored_candidates
                                if j.get("downstream_shortage", 0) > 0
                            ]
                            if shortage_candidates:
                                best_score, best_setup, best_total, chosen_job = shortage_candidates[0]

        if can_wait and next_event:
            if best_score < 0.1:
                continue

        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])

    if not actions and assignable_machines and ready_jobs:
        global_best_score = -1
        global_best_setup = float("inf")
        global_best_total = float("inf")
        global_best_machine = None
        global_best_job = None
        for machine in assignable_machines:
            if machine in used_machines:
                continue
            candidates = [
                job for job in ready_jobs
                if machine in job.get("machine_metrics", {}) and job["job_id"] not in used_jobs
            ]
            for job in candidates:
                total_time = job["machine_metrics"][machine]["total_time"]
                setup_time = job["machine_metrics"][machine].get("setup_time", 0.0)
                ds_state = job.get("deadline_state") or {}
                slack = ds_state.get("slack")
                if slack is None:
                    slack = float("inf")
                urgency_factor = 0.0 if slack == float("inf") else 1.0 / (slack + 1.0)
                downstream_shortage = job.get("downstream_shortage", 0)
                downstream_bonus = 1.0 if downstream_shortage > 0 else 0.0
                score = urgency_factor / (1.0 + total_time) + downstream_bonus
                if (score > global_best_score) or \
                   (abs(score - global_best_score) < 1e-6 and setup_time < global_best_setup) or \
                   (abs(score - global_best_score) < 1e-6 and abs(setup_time - global_best_setup) < 1e-6 and total_time < global_best_total):
                    global_best_score = score
                    global_best_setup = setup_time
                    global_best_total = total_time
                    global_best_machine = machine
                    global_best_job = job["job_id"]
        if global_best_job is not None:
            actions.append({"machine": global_best_machine, "job_id": global_best_job})

    return actions