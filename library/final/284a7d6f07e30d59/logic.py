def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    used_machines = set()
    used_jobs = set()

    def critical_slack(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        # 选择最紧急的窗口：slack 最小
        return min(float(w.get("slack", float("inf"))) for w in windows)

    # 按关键松弛时间升序排序，越紧急越优先；slack相同时按delay_rate降序，job_id升序保证确定
    sorted_jobs = sorted(
        ready_jobs,
        key=lambda job: (
            critical_slack(job),
            -max((w.get("delay_rate", 0.0) for w in job.get("order_windows", []) if w.get("slack") is not None), default=0.0),
            job["job_id"]
        )
    )

    for job in sorted_jobs:
        if job["job_id"] in used_jobs:
            continue
        metrics = job.get("machine_metrics", {})
        available_machines = [m for m in assignable_machines if m in metrics and m not in used_machines]
        if not available_machines:
            continue

        cs = critical_slack(job)
        # 计算每台可用机器的延迟风险 = max(0, total_time - cs)
        # 选择延迟风险最小的机器；风险相同时选total_time最小的；仍相同选机器id
        def machine_risk_key(m):
            total_time = float(metrics[m]["total_time"])
            risk = max(0.0, total_time - cs) if cs != float("inf") else total_time  # 若无窗口，退化为最快机器
            return (risk, total_time, m)
        
        best_machine = min(available_machines, key=machine_risk_key)
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions