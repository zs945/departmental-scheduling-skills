# 模块级全局等待标记，确保整个仿真只尝试一次战略留空
_wait_used = False

def run(skill_state):
    global _wait_used

    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get("idle_machines", [])
            if str(machine).startswith("D")
        ]

    ready_jobs = []
    for raw_job in skill_state.get("ready_jobs", []):
        if "assignable_machines" not in skill_state and int(raw_job.get("op_type", -1)) != 1:
            continue
        job = dict(raw_job)
        if "machine_metrics" not in job:
            options = list(job.get("machine_options", []))
            times = list(job.get("processing_times", []))
            job["machine_metrics"] = {
                machine: {
                    "processing_time": float(times[index]),
                    "setup_time": 0.0,
                    "total_time": float(times[index]),
                }
                for index, machine in enumerate(options)
                if index < len(times)
            }
        ready_jobs.append(job)

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    can_wait = skill_state.get("can_strategically_wait", False)
    next_evt = skill_state.get("next_event")

    for machine in assignable_machines:
        if machine in used_machines:
            continue
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue

        # 战略留空判断：只允许全仿真一次，且仅当无零换模、无短缺、安全间隙
        if can_wait and next_evt is not None and not _wait_used:
            # 检查是否存在零换模任务（不等待）
            has_zero_setup = any(
                job["machine_metrics"][machine]["setup_time"] == 0
                for job in candidates
            )
            if not has_zero_setup:
                # 检查所有候选的下游短缺是否均为0
                all_zero_shortage = all(
                    job.get("downstream_shortage", 0) == 0
                    for job in candidates
                )
                if all_zero_shortage:
                    min_slack = float('inf')
                    min_total = float('inf')
                    for job in candidates:
                        slack = (job.get("deadline_state") or {}).get("slack")
                        if slack is not None:
                            min_slack = min(min_slack, slack)
                        total = job["machine_metrics"][machine]["total_time"]
                        min_total = min(min_total, total)
                    # 等待条件：slack充裕且间隙时间小于最短加工时间的一半
                    if (min_slack > next_evt["time_gap"] + min_total and
                        next_evt["time_gap"] < min_total * 0.5):
                        _wait_used = True
                        continue  # 此机器等待，不分配任务

        # Baseline: shortest actual occupied time; raw shortage and deadline facts break ties.
        candidates.sort(
            key=lambda job: (
                float(job["machine_metrics"][machine]["total_time"]),
                -int(job.get("downstream_shortage", 0)),
                float((job.get("deadline_state") or {}).get("slack") if (job.get("deadline_state") or {}).get("slack") is not None else float("inf")),
                -float((job.get("deadline_state") or {}).get("delay_rate", 0.0)),
                str(job["job_id"]),
            )
        )
        chosen_job = candidates[0]
        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions