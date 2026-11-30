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

    can_strategically_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event") or {}
    time_gap = next_event.get("time_gap") if can_strategically_wait else None

    for machine in assignable_machines:
        if machine in used_machines:
            continue
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue

        # 紧迫性判断：缺件、已延期或slack不足以等待
        urgent = []
        non_urgent = []
        for job in candidates:
            downstream_shortage = int(job.get("downstream_shortage", 0))
            deadline_state = job.get("deadline_state") or {}
            slack = deadline_state.get("slack")
            if slack is None:
                slack = float('inf')
            delay_rate = float(deadline_state.get("delay_rate", 0.0))
            total_time = job["machine_metrics"][machine]["total_time"]

            # 紧迫条件1：缺件
            if downstream_shortage > 0:
                urgent.append(job)
            # 紧迫条件2：已延期
            elif slack < 0:
                urgent.append(job)
            # 紧迫条件3：如果下一事件存在，且任务会跨越该事件，检查slack是否足够
            elif can_strategically_wait and time_gap is not None and total_time > time_gap:
                if slack < total_time + time_gap + 5.0:
                    urgent.append(job)
                else:
                    non_urgent.append(job)
            else:
                non_urgent.append(job)

        # 若无紧迫任务，且可战略性等待，且所有候选都跨事件，则留空
        assign_now = True
        if not urgent:
            if can_strategically_wait and time_gap is not None:
                min_total_time = min(job["machine_metrics"][machine]["total_time"] for job in candidates)
                if time_gap < min_total_time:
                    assign_now = False

        if not assign_now:
            continue  # 留空这台机器

        # 派工：如果有紧迫任务，从紧迫池中选择；否则从所有候选选择
        selection_pool = urgent if urgent else candidates
        selection_pool.sort(
            key=lambda job: (
                -int(job.get("downstream_shortage", 0)),
                float((job.get("deadline_state") or {}).get("slack") if (job.get("deadline_state") or {}).get("slack") is not None else float("inf")),
                -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
                float(job["machine_metrics"][machine]["total_time"]),
                str(job["job_id"]),
            )
        )
        chosen_job = selection_pool[0]
        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions