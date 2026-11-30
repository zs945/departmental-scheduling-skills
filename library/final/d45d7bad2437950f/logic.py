def run(skill_state):
    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get("idle_machines", [])
            if str(machine).startswith("F")
        ]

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
    used_machines = set()
    used_jobs = set()

    def best_window(job):
        windows = job.get("order_windows", [])
        if not windows:
            return (float("inf"), 0.0, float("inf"), float("inf"))
        return min(
            (
                float(window.get("slack", float("inf"))),
                -float(window.get("delay_rate", 0.0)),
                int(window.get("other_product_units", 0)),
                int(window.get("product_units", 0)),
            )
            for window in windows
        )

    # 构建任务排序列表：只包含至少有一台当前可分配机器的任务
    job_entries = []
    assignable_set = set(assignable_machines)
    for job in ready_jobs:
        available_machines = [m for m in job.get("machine_metrics", {}) if m in assignable_set]
        if not available_machines:
            continue
        cur_machine_count = len(available_machines)
        min_total_time = min(job["machine_metrics"][m]["total_time"] for m in available_machines)
        job_entries.append({
            "job": job,
            "available_machines": available_machines,
            "cur_machine_count": cur_machine_count,
            "min_total_time": min_total_time,
            "best_window": best_window(job),
        })

    # 排序：最少可选机器数优先，其次最快处理时间，再按订单窗口紧急性，最后按job_id保证确定性
    job_entries.sort(key=lambda e: (
        e["cur_machine_count"],
        e["min_total_time"],
        e["best_window"],
        str(e["job"]["job_id"]),
    ))

    # 依次为每个任务分配最快的空闲机器
    for entry in job_entries:
        if entry["job"]["job_id"] in used_jobs:
            continue
        # 在该任务可用的机器中，排除已用机器，并按总时间升序排序
        candidate_machines = [m for m in entry["available_machines"] if m not in used_machines]
        if not candidate_machines:
            continue
        candidate_machines.sort(key=lambda m: entry["job"]["machine_metrics"][m]["total_time"])
        chosen_machine = candidate_machines[0]
        actions.append({"machine": chosen_machine, "job_id": entry["job"]["job_id"]})
        used_machines.add(chosen_machine)
        used_jobs.add(entry["job"]["job_id"])

    return actions