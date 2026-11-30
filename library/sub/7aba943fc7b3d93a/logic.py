machine_last_product_type = {}

def run(skill_state):
    global machine_last_product_type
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

        # 非支配筛选：基于 total_time, -downstream_shortage, slack, -delay_rate
        def is_dominated(j1, j2, m):
            t1 = j1["machine_metrics"][m]["total_time"]
            s1 = -j1.get("downstream_shortage", 0)
            sl1 = (j1.get("deadline_state") or {}).get("slack")
            d1 = -((j1.get("deadline_state") or {}).get("delay_rate", 0.0))
            t2 = j2["machine_metrics"][m]["total_time"]
            s2 = -j2.get("downstream_shortage", 0)
            sl2 = (j2.get("deadline_state") or {}).get("slack")
            d2 = -((j2.get("deadline_state") or {}).get("delay_rate", 0.0))
            if sl1 is None:
                sl1 = float("inf")
            if sl2 is None:
                sl2 = float("inf")
            return (t2 <= t1 and s2 <= s1 and sl2 <= sl1 and d2 <= d1) and (t2 < t1 or s2 < s1 or sl2 < sl1 or d2 < d1)

        non_dominated = []
        for i, job in enumerate(candidates):
            dominated = False
            for j, job2 in enumerate(candidates):
                if i != j and is_dominated(job, job2, machine):
                    dominated = True
                    break
            if not dominated:
                non_dominated.append(job)

        if not non_dominated:
            # 回退：无非支配解时按原 total_time 排序
            candidates.sort(
                key=lambda job: (
                    float(job["machine_metrics"][machine]["total_time"]),
                    -int(job.get("downstream_shortage", 0)),
                    float((job.get("deadline_state") or {}).get("slack") if (job.get("deadline_state") or {}).get("slack") is not None else float("inf")),
                    -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
                    str(job["job_id"]),
                )
            )
            non_dominated = candidates  # 回退到整个候选集

        # 选择任务：优先产品类型连续，其次 setup_time 最小
        last_type = machine_last_product_type.get(machine, None)
        same_type = [j for j in non_dominated if j.get("product_type") == last_type]
        if same_type:
            same_type.sort(key=lambda j: j["machine_metrics"][machine]["setup_time"])
            chosen_job = same_type[0]
        else:
            non_dominated.sort(key=lambda j: j["machine_metrics"][machine]["setup_time"])
            chosen_job = non_dominated[0]

        machine_last_product_type[machine] = chosen_job["product_type"]  # 记录本次任务类型

        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions
