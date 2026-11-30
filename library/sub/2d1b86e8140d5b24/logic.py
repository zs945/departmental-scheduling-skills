def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    used_machines = set()
    used_jobs = set()

    # 任务紧急度排序：slack 越小越紧急，delay_rate 越大越紧急，downstream_shortage 越大越紧急
    def job_priority(job):
        deadline_state = job.get("deadline_state") or {}
        slack = deadline_state.get("slack")
        if slack is None:
            slack = float("inf")
        delay_rate = deadline_state.get("delay_rate", 0.0)
        downstream_shortage = job.get("downstream_shortage", 0)
        return (slack, -delay_rate, -downstream_shortage)

    sorted_jobs = sorted(ready_jobs, key=job_priority)

    # 为每个任务选择当前未使用且 total_time 最小的机器
    for job in sorted_jobs:
        if job["job_id"] in used_jobs:
            continue
        machine_metrics = job.get("machine_metrics", {})
        # 仅保留在 assignable_machines 中且未被使用的机器
        available_machines = [
            m for m in assignable_machines
            if m in machine_metrics and m not in used_machines
        ]
        if not available_machines:
            continue
        # 选择 total_time 最小的机器
        best_machine = min(
            available_machines,
            key=lambda m: machine_metrics[m]["total_time"]
        )
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions
