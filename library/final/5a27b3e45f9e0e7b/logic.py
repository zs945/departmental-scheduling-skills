def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    if not assignable_machines or not ready_jobs:
        return []

    # 1. 支配筛除
    def get_min_slack(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        return min(float(w.get("slack", float("inf"))) for w in windows)

    def is_dominated(job_a, job_b, machines):
        """Return True if job_a dominates job_b."""
        a_metrics = job_a.get("machine_metrics", {})
        b_metrics = job_b.get("machine_metrics", {})
        a_slack = get_min_slack(job_a)
        b_slack = get_min_slack(job_b)

        # Compare total_time on every machine
        all_less_eq = True
        strict = False
        for m in machines:
            a_time = float(a_metrics.get(m, {}).get("total_time", float("inf")))
            b_time = float(b_metrics.get(m, {}).get("total_time", float("inf")))
            if a_time > b_time:
                all_less_eq = False
                break
            if a_time < b_time:
                strict = True
        if not all_less_eq:
            return False

        if a_slack > b_slack:
            return False
        if a_slack < b_slack:
            strict = True

        return strict  # at least one strict inequality

    pending_jobs = list(ready_jobs)
    non_dominated = []
    for i, job1 in enumerate(pending_jobs):
        dominated = False
        for job2 in pending_jobs:
            if job1 is job2:
                continue
            if is_dominated(job2, job1, assignable_machines):
                dominated = True
                break
        if not dominated:
            non_dominated.append(job1)

    # 2. 构建所有可行指派对并评分
    URGENCY_WEIGHT = 20.0
    assignments = []
    for job in non_dominated:
        min_slack = get_min_slack(job)
        urgency_penalty = max(0.0, -min_slack) * URGENCY_WEIGHT  # 仅负slack惩罚
        metrics = job.get("machine_metrics", {})
        for m in assignable_machines:
            if m in metrics:
                total_time = float(metrics[m]["total_time"])
                score = total_time + urgency_penalty
                assignments.append((score, m, job["job_id"]))

    # 3. 按评分升序，贪心分配
    assignments.sort(key=lambda x: x[0])
    used_machines = set()
    used_jobs = set()
    actions = []
    for _, machine, job_id in assignments:
        if machine not in used_machines and job_id not in used_jobs:
            actions.append({"machine": machine, "job_id": job_id})
            used_machines.add(machine)
            used_jobs.add(job_id)
        if len(used_machines) == len(assignable_machines):
            break

    return actions