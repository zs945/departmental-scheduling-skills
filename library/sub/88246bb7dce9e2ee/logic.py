def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    pending_jobs = list(ready_jobs)
    available_machines = set(assignable_machines)
    used_jobs = set()

    while available_machines and pending_jobs:
        # 定义任务紧急度排序键
        def sort_key(job):
            ds = job.get("deadline_state") or {}
            slack = ds.get("slack")
            if slack is None:
                slack = float("inf")
            else:
                slack = float(slack)
            delay_rate = float(ds.get("delay_rate", 0.0))
            short = int(job.get("downstream_shortage", 0))
            return (slack, -delay_rate, -short, job["job_id"])

        pending_jobs.sort(key=sort_key)

        chosen_job = None
        for job in pending_jobs:
            # 获取当前可用机器中能加工此job的机器
            candidate_machines = [m for m in available_machines if m in job.get("machine_metrics", {})]
            if candidate_machines:
                chosen_job = job
                # 选择总时间最小的机器
                best_machine = min(candidate_machines, key=lambda m: job["machine_metrics"][m]["total_time"])
                actions.append({"machine": best_machine, "job_id": job["job_id"]})
                available_machines.remove(best_machine)
                used_jobs.add(job["job_id"])
                break
        if chosen_job is None:
            # 没有任何未分配任务可在剩余机器上加工
            break
        # 更新待分配任务列表，移除已分配的任务
        pending_jobs = [j for j in pending_jobs if j["job_id"] not in used_jobs]

    return actions