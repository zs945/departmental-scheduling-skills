def run(skill_state):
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

    # --- 机器排序以实现负载均衡：优先让能快速处理最紧急任务的机器先选 ---
    min_slack = float('inf')
    for job in ready_jobs:
        slack = (job.get("deadline_state") or {}).get("slack")
        if slack is not None and slack < min_slack:
            min_slack = slack
    if min_slack == float('inf'):
        min_slack = None

    def machine_urgency_key(machine):
        if min_slack is None:
            return float('inf')
        min_total = float('inf')
        for job in ready_jobs:
            metrics = job.get("machine_metrics", {})
            if machine in metrics:
                slack = (job.get("deadline_state") or {}).get("slack")
                if slack is not None and slack == min_slack:
                    total_time = metrics[machine]["total_time"]
                    if total_time < min_total:
                        min_total = total_time
        return min_total if min_total != float('inf') else float('inf')

    sorted_machines = sorted(assignable_machines, key=lambda m: (machine_urgency_key(m), str(m)))

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    def dominates(job_a, job_b, machine):
        ma = job_a["machine_metrics"][machine]
        mb = job_b["machine_metrics"][machine]
        a_slack = (job_a.get("deadline_state") or {}).get("slack")
        if a_slack is None:
            a_slack = float('inf')
        b_slack = (job_b.get("deadline_state") or {}).get("slack")
        if b_slack is None:
            b_slack = float('inf')
        a_delay = (job_a.get("deadline_state") or {}).get("delay_rate", 0.0)
        b_delay = (job_b.get("deadline_state") or {}).get("delay_rate", 0.0)
        a_short = int(job_a.get("downstream_shortage", 0))
        b_short = int(job_b.get("downstream_shortage", 0))
        if (ma["total_time"] <= mb["total_time"] and a_short >= b_short and a_slack <= b_slack and a_delay >= b_delay):
            if (ma["total_time"] < mb["total_time"] or a_short > b_short or a_slack < b_slack or a_delay > b_delay):
                return True
        return False

    for machine in sorted_machines:
        if machine in used_machines:
            continue
        candidates = [
            job for job in pending_jobs
            if machine in job.get("machine_metrics", {})
        ]
        if not candidates:
            continue

        # Dominance filtering
        non_dominated = []
        for job in candidates:
            dominated = False
            for other in candidates:
                if job != other and dominates(other, job, machine):
                    dominated = True
                    break
            if not dominated:
                non_dominated.append(job)
        if non_dominated:
            candidates = non_dominated

        # --- 基于产品类型批量加工窗口，带改进的紧急切换分支 ---
        same_type_jobs = [job for job in candidates if job["machine_metrics"][machine]["setup_time"] == 0.0]
        if same_type_jobs:
            max_delay_same = max(
                (float((job.get("deadline_state") or {}).get("delay_rate", 0.0)) for job in same_type_jobs),
                default=0.0
            )
            urgent_other = False
            for job in candidates:
                if job["machine_metrics"][machine]["setup_time"] > 0:
                    shortage = int(job.get("downstream_shortage", 0))
                    slack = (job.get("deadline_state") or {}).get("slack")
                    if slack is None:
                        slack = float('inf')
                    total_time = job["machine_metrics"][machine]["total_time"]
                    delay_rate = float((job.get("deadline_state") or {}).get("delay_rate", 0.0))
                    if shortage > 0 and slack < total_time and delay_rate >= max_delay_same:
                        urgent_other = True
                        break
            if not urgent_other:
                candidates = same_type_jobs
        # --- 批量窗口逻辑结束 ---

        # 调整后的排序键：slack, -shortage, total_time, -delay_rate, job_id
        candidates.sort(
            key=lambda job: (
                float((job.get("deadline_state") or {}).get("slack") if (job.get("deadline_state") or {}).get("slack") is not None else float("inf")),
                -int(job.get("downstream_shortage", 0)),
                float(job["machine_metrics"][machine]["total_time"]),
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