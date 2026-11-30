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

    # 按任务紧急度排序：slack小、delay_rate大等优先
    sorted_jobs = sorted(ready_jobs, key=lambda job: best_window(job))

    for job in sorted_jobs:
        if job["job_id"] in used_jobs:
            continue
        machine_metrics = job.get("machine_metrics", {})
        # 可用的且未使用的机器
        available_machines = [m for m in assignable_machines if m in machine_metrics and m not in used_machines]
        if not available_machines:
            continue
        # 选 total_time 最小的机器
        best_machine = min(available_machines, key=lambda m: machine_metrics[m]["total_time"])
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions