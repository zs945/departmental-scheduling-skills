import math

def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    # 计算全局压力指标
    n = len(ready_jobs)
    if n == 0:
        return []
    shortage_cnt = sum(1 for job in ready_jobs if job.get("downstream_shortage", 0) > 0)
    delay_cnt = sum(1 for job in ready_jobs if (job.get("deadline_state") or {}).get("slack", 0) < 0)
    shortage_ratio = shortage_cnt / n
    delay_ratio = delay_cnt / n
    x = max(shortage_ratio, delay_ratio)
    # Sigmoid 动态 β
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

        def get_score(job):
            total_time = float(job["machine_metrics"][machine]["total_time"])
            shortage = float(job.get("downstream_shortage", 0))
            delay_rate = float((job.get("deadline_state") or {}).get("delay_rate", 0.0))
            machine_count = len(job.get("machine_metrics", {}))
            score = total_time - beta * max(0.0, shortage) * delay_rate - 0.1 / (machine_count + 1)
            return score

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
