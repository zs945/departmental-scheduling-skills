def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    used_machines = set()
    used_jobs = set()

    # 按订单松弛时间升序，紧急任务优先；平局时优先短缺多、延期费率高、job_id字典序。
    sorted_jobs = sorted(
        ready_jobs,
        key=lambda j: (
            float((j.get("deadline_state") or {}).get("slack") if (j.get("deadline_state") or {}).get("slack") is not None else float("inf")),
            -int(j.get("downstream_shortage", 0)),
            -float((j.get("deadline_state") or {}).get("delay_rate", 0.0)),
            str(j["job_id"]),
        )
    )

    for job in sorted_jobs:
        if job["job_id"] in used_jobs:
            continue
        # 获取该任务在所有空闲机器上的可用性
        candidate_machines = [
            m for m in assignable_machines
            if m not in used_machines and m in job.get("machine_metrics", {})
        ]
        if not candidate_machines:
            continue
        # 选择总时间最小的机器（最快机器），使得该订单剩余松弛时间最大化
        best_machine = min(
            candidate_machines,
            key=lambda m: float(job["machine_metrics"][m]["total_time"])
        )
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions
