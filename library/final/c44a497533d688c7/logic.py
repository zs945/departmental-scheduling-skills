def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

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

    # 按紧急程度排序：slack 最小优先
    sorted_jobs = sorted(ready_jobs, key=lambda j: best_window(j))

    for job in sorted_jobs:
        if job["job_id"] in used_jobs:
            continue
        # 获取该任务可用的机器（未使用且在assignable中）
        available_machines = [
            m for m in assignable_machines
            if m not in used_machines and m in job.get("machine_metrics", {})
        ]
        if not available_machines:
            continue

        min_slack = best_window(job)[0]
        # 筛选满足完成松弛 >= 18 的机器（为慢速配送预留）
        feasible_machines = []
        for m in available_machines:
            total_time = float(job["machine_metrics"][m]["total_time"])
            predicted_slack = min_slack - total_time
            if predicted_slack >= 18:
                feasible_machines.append(m)

        # 选择机器
        if feasible_machines:
            chosen_machine = min(feasible_machines, key=lambda m: float(job["machine_metrics"][m]["total_time"]))
        else:
            chosen_machine = min(available_machines, key=lambda m: float(job["machine_metrics"][m]["total_time"]))

        actions.append({"machine": chosen_machine, "job_id": job["job_id"]})
        used_machines.add(chosen_machine)
        used_jobs.add(job["job_id"])

    return actions