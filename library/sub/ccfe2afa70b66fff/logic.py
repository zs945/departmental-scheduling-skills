import math

def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]
    n = len(ready_jobs)
    if n == 0:
        return []

    can_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event")
    time_gap = float("inf")
    if can_wait and next_event:
        time_gap = float(next_event.get("time_gap", 0))

    shortage_cnt = sum(1 for job in ready_jobs if job.get("downstream_shortage", 0) > 0)
    delay_cnt = sum(1 for job in ready_jobs if (job.get("deadline_state") or {}).get("slack", 0) < 0)
    shortage_ratio = shortage_cnt / n
    delay_ratio = delay_cnt / n
    x = max(shortage_ratio, delay_ratio)
    beta = 0.2 / (1 + math.exp(-10 * (x - 0.3)))

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    for machine in assignable_machines:
        if machine in used_machines:
            continue
        candidates = [job for job in pending_jobs if machine in job.get("machine_metrics", {})]
        if not candidates:
            continue

        # 稀缺机器留空判断：唯一空闲机器、下一事件极近、无紧急任务、无零换模候选
        if (len(assignable_machines) == 1 and can_wait and time_gap != float("inf") and time_gap < 1.0):
            # 防止连续多个事件重复等待同一可执行任务：若下一事件为同刻采购到货事件，
            # 等待不会带来新的可执行任务，只会在同一状态上再次决策，故禁止留空。
            repeating_wait = (
                time_gap <= 0.0
                and next_event is not None
                and str(next_event.get("event_type", "")) == "Part_Arrival"
                and str(next_event.get("resource_scope", "")) == "procurement_arrival"
            )
            if not repeating_wait:
                urgent = False
                zero_setup = False
                for job in candidates:
                    metrics = job["machine_metrics"][machine]
                    total = float(metrics["total_time"])
                    setup = float(metrics["setup_time"])
                    if setup == 0:
                        zero_setup = True
                    shortage = int(job.get("downstream_shortage", 0))
                    slack = (job.get("deadline_state") or {}).get("slack")
                    if shortage > 0:
                        urgent = True
                        break
                    if slack is not None and float(slack) < time_gap + total + 1.0:
                        urgent = True
                        break
                if not urgent and not zero_setup:
                    continue  # 留空该机器

        def get_score(job):
            total_time = float(job["machine_metrics"][machine]["total_time"])
            shortage = float(job.get("downstream_shortage", 0))
            delay_rate = float((job.get("deadline_state") or {}).get("delay_rate", 0.0))
            machine_count = len(job.get("machine_metrics", {}))
            return total_time - beta * max(0.0, shortage) * delay_rate - 0.1 / (machine_count + 1)

        candidates.sort(key=lambda j: (
            get_score(j),
            -int(j.get("downstream_shortage", 0)),
            float((j.get("deadline_state") or {}).get("slack") if (j.get("deadline_state") or {}).get("slack") is not None else float("inf")),
            -float((j.get("deadline_state") or {}).get("delay_rate", 0.0)),
            str(j["job_id"])
        ))
        chosen_job = candidates[0]
        actions.append({"machine": machine, "job_id": chosen_job["job_id"]})
        used_machines.add(machine)
        used_jobs.add(chosen_job["job_id"])
        pending_jobs = [job for job in pending_jobs if job["job_id"] not in used_jobs]

    return actions