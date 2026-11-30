def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    used_machines = set()
    used_jobs = set()

    # 构建待处理任务列表（排除已被分配的任务，初始为空）
    pending_jobs = [job for job in ready_jobs if job["job_id"] not in used_jobs]

    # 定义排序键：松弛时间小优先，其次延迟费率大优先，再次缺件数量大优先
    def sort_key(job):
        ds = job.get("deadline_state") or {}
        slack = ds.get("slack")
        if slack is None:
            slack = float('inf')
        delay_rate = ds.get("delay_rate", 0.0)
        shortage = int(job.get("downstream_shortage", 0))
        return (slack, -delay_rate, -shortage, job["job_id"])

    pending_jobs.sort(key=sort_key)

    # 为最紧急的任务依次分配最快空闲机器
    for job in pending_jobs:
        metrics = job.get("machine_metrics", {})
        # 找出当前可分配且未占用的机器
        available_machines = [m for m in assignable_machines if m in metrics and m not in used_machines]
        if not available_machines:
            continue  # 该任务当前无可用机器，等待下次决策
        # 选择 total_time 最小的机器
        best_machine = min(available_machines, key=lambda m: metrics[m]["total_time"])
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions