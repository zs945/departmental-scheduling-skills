def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    available_machines = set(assignable_machines)
    pending_jobs = list(ready_jobs)

    def best_window(job):
        windows = job.get("order_windows", [])
        if not windows:
            return (float("inf"), 0.0, float("inf"), float("inf"))
        # 寻找最紧急的窗口：最小slack，然后最大delay_rate，然后最小other_product_units，最小product_units
        return min(
            (
                float(window.get("slack", float("inf"))),
                -float(window.get("delay_rate", 0.0)),  # 取负以便min时选最大delay_rate
                int(window.get("other_product_units", 0)),
                int(window.get("product_units", 0)),
            )
            for window in windows
        )

    while available_machines and pending_jobs:
        # 按紧急度排序任务
        pending_jobs.sort(key=lambda job: best_window(job))
        
        chosen_job = None
        best_machine = None
        best_cost = float("inf")
        
        # 寻找第一个有可用机器的任务
        for job in pending_jobs:
            job_metrics = job.get("machine_metrics", {})
            candidate_machines = [m for m in available_machines if m in job_metrics]
            if not candidate_machines:
                continue
            # 获取该任务最紧急窗口的slack和delay_rate
            windows = job.get("order_windows", [])
            if not windows:
                chosen_job = job
                # 无窗口信息，直接选total_time最小的机器
                best_machine = min(candidate_machines, key=lambda m: job_metrics[m]["total_time"])
                break
            # 从最佳窗口提取slack和delay_rate
            bw = best_window(job)
            slack = bw[0]
            delay_rate = -bw[1]  # 取正
            # 计算每个候选机器的延迟成本
            best_machine_for_job = None
            min_delay_cost = float("inf")
            min_total_time = float("inf")
            for m in candidate_machines:
                total_time = float(job_metrics[m]["total_time"])
                delay_cost = max(0.0, total_time - slack) * delay_rate
                if delay_cost < min_delay_cost or (delay_cost == min_delay_cost and total_time < min_total_time):
                    min_delay_cost = delay_cost
                    min_total_time = total_time
                    best_machine_for_job = m
            chosen_job = job
            best_machine = best_machine_for_job
            break
        
        if chosen_job is None:
            break  # 没有任务可分配
        
        actions.append({"machine": best_machine, "job_id": chosen_job["job_id"]})
        available_machines.remove(best_machine)
        pending_jobs.remove(chosen_job)

    return actions