def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    used_machines = set()
    used_jobs = set()

    # 辅助函数：取任务的最小slack，忽略空窗口
    def get_min_slack(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        return min(float(w.get("slack", float("inf"))) for w in windows)

    # 按最小slack升序排序任务，slack相同用job_id作为平局
    sorted_jobs = sorted(ready_jobs, key=lambda j: (get_min_slack(j), str(j["job_id"])))

    for job in sorted_jobs:
        job_id = job["job_id"]
        if job_id in used_jobs:
            continue
        metrics = job.get("machine_metrics", {})
        # 当前决策时刻可用的机器（未占用且在可分配列表中）
        available = [m for m in assignable_machines if m in metrics and m not in used_machines]
        if not available:
            continue

        task_slack = get_min_slack(job)
        SLOW_TRANSPORT_TIME = 18   # 模式1运输时间，满足松弛条件即可创造降本机会

        # 筛选完成松弛 >= SLOW_TRANSPORT_TIME 的机器
        eligible = [m for m in available if task_slack - metrics[m]["total_time"] >= SLOW_TRANSPORT_TIME]

        if eligible:
            # 在满足条件的机器中选择 total_time 最小的
            best_machine = min(eligible, key=lambda m: (metrics[m]["total_time"], m))
        else:
            # 否则选择全局 total_time 最小的
            best_machine = min(available, key=lambda m: (metrics[m]["total_time"], m))

        actions.append({"machine": best_machine, "job_id": job_id})
        used_machines.add(best_machine)
        used_jobs.add(job_id)

        # 若机器已全部占用，提前终止
        if len(used_machines) == len(assignable_machines):
            break

    return actions