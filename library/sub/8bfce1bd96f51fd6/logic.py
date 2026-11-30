def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    used_machines = set()
    used_jobs = set()

    # 按 slack 升序排序任务（松弛越小越紧急），同松弛时用 downstream_shortage 和 delay_rate 打破平局
    sorted_jobs = sorted(ready_jobs, key=lambda job: (
        float((job.get("deadline_state") or {}).get("slack") if (job.get("deadline_state") or {}).get("slack") is not None else float("inf")),
        -int(job.get("downstream_shortage", 0)),
        -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
        str(job["job_id"])
    ))

    for job in sorted_jobs:
        if job["job_id"] in used_jobs:
            continue
        metrics = job.get("machine_metrics", {})
        # 该任务可用且尚未被占用的机器
        available_machines = [m for m in assignable_machines if m in metrics and m not in used_machines]
        if not available_machines:
            continue
        # 选择 total_time 最小的机器，若并列用机器名固定顺序
        best_machine = min(available_machines, key=lambda m: (metrics[m]["total_time"], m))
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])
        if len(used_machines) == len(assignable_machines):
            break

    return actions