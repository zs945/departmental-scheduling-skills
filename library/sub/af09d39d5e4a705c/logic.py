def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]
    
    actions = []
    used_machines = set()
    used_jobs = set()
    pending_jobs = list(ready_jobs)
    
    while True:
        # 筛选当前可用的候选任务：至少存在一台可用的、未使用的且能加工该任务的机器
        candidates = []
        for job in pending_jobs:
            if job["job_id"] in used_jobs:
                continue
            # 找出本任务可用的机器（未使用且可加工）
            available = [m for m in assignable_machines 
                         if m not in used_machines 
                         and m in job.get("machine_metrics", {})]
            if not available:
                continue
            # 计算该任务在可用机器上的最小 total_time，用于排序
            min_total = min(job["machine_metrics"][m]["total_time"] for m in available)
            # 获取 deadline 信息
            ds = job.get("deadline_state") or {}
            slack = ds.get("slack")
            if slack is None:
                slack = float("inf")  # 无 slack 视为无限松弛
            delay_rate = float(ds.get("delay_rate", 0.0))
            # 风险比：单位时间节约的延期成本（若 delay_rate=0 或 min_total=0 则为 0）
            risk = delay_rate / min_total if delay_rate > 0 and min_total > 0 else 0.0
            shortage = int(job.get("downstream_shortage", 0))
            candidates.append({
                "job": job,
                "slack": slack,
                "risk": risk,
                "shortage": shortage,
                "min_total": min_total,
                "job_id": str(job["job_id"])
            })
        if not candidates:
            break  # 无任务可分配
        
        # 排序：slack 升序（越紧急越前），风险比降序，缺件数降序，最小耗时升序，最后 job_id
        candidates.sort(key=lambda x: (
            x["slack"],
            -x["risk"],
            -x["shortage"],
            x["min_total"],
            x["job_id"]
        ))
        chosen_info = candidates[0]
        chosen_job = chosen_info["job"]
        
        # 为选中的任务分配最快的可用机器
        available_for_job = [m for m in assignable_machines 
                             if m not in used_machines 
                             and m in chosen_job["machine_metrics"]]
        best_machine = min(available_for_job, 
                           key=lambda m: chosen_job["machine_metrics"][m]["total_time"])
        
        actions.append({"machine": best_machine, "job_id": chosen_job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(chosen_job["job_id"])
        # 从 pending 中移除已用的任务（可选，因为循环中会用 used_jobs 过滤）
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]
    
    return actions