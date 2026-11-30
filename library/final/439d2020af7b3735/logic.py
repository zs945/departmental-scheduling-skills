def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]
    
    # 提取每个任务的关键窗口信息
    job_info = []
    for job in ready_jobs:
        windows = job.get("order_windows", [])
        if not windows:
            min_slack = float("inf")
            delay_rate = 0.0
        else:
            # 找到 slack 最小的窗口，如果相同选 delay_rate 最大的
            best = min(windows, key=lambda w: (w.get("slack", float("inf")), -w.get("delay_rate", 0.0)))
            min_slack = float(best.get("slack", float("inf")))
            delay_rate = float(best.get("delay_rate", 0.0))
        job_info.append({
            "job": job,
            "slack": min_slack,
            "delay_rate": delay_rate
        })
    
    # 按 slack 升序排序，slack 越小越紧急，平局时 delay_rate 大的优先，再平局 job_id 字典序
    job_info.sort(key=lambda x: (x["slack"], -x["delay_rate"], x["job"]["job_id"]))
    
    actions = []
    available_machines = set(assignable_machines)
    used_jobs = set()
    
    for info in job_info:
        job = info["job"]
        if job["job_id"] in used_jobs:
            continue
        slack = info["slack"]
        delay_rate = info["delay_rate"]
        
        # 候选机器：在 available_machines 中且在该任务的 machine_metrics 中
        candidates = [m for m in available_machines if m in job.get("machine_metrics", {})]
        if not candidates:
            continue
        
        # 计算每个候选机器的预期延迟成本
        best_machine = None
        best_cost = float("inf")
        best_total_time = float("inf")
        best_machine_id = ""
        for m in candidates:
            total_time = float(job["machine_metrics"][m]["total_time"])
            lateness = max(0.0, total_time - slack)
            cost = lateness * delay_rate
            # 选择最小 cost，平局选 total_time 最小，再平局选机器 ID 最小
            if cost < best_cost or (cost == best_cost and total_time < best_total_time) or (cost == best_cost and total_time == best_total_time and m < best_machine_id):
                best_cost = cost
                best_total_time = total_time
                best_machine = m
                best_machine_id = m
        
        if best_machine is not None:
            actions.append({"machine": best_machine, "job_id": job["job_id"]})
            used_jobs.add(job["job_id"])
            available_machines.remove(best_machine)
    
    return actions
