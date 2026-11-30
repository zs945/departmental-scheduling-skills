def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    if not assignable_machines or not ready_jobs:
        return []

    # Sort jobs by urgency: smallest slack first, then by shortage desc, then delay_rate desc
    def sort_key(job):
        ds = job.get("deadline_state") or {}
        slack = ds.get("slack")
        if slack is None:
            slack = float("inf")
        shortage = -int(job.get("downstream_shortage", 0))
        delay_rate = -float(ds.get("delay_rate", 0.0))
        return (slack, shortage, delay_rate, str(job["job_id"]))

    pending_jobs = list(ready_jobs)
    pending_jobs.sort(key=sort_key)

    used_machines = set()
    used_jobs = set()
    actions = []

    for job in pending_jobs:
        if job["job_id"] in used_jobs:
            continue
        # Find available machines for this job
        available = []
        for m in assignable_machines:
            if m in used_machines:
                continue
            metrics = job.get("machine_metrics", {}).get(m)
            if metrics:
                total_time = float(metrics["total_time"])
                available.append((m, total_time))
        if not available:
            continue
        # Choose the machine with smallest total_time
        available.sort(key=lambda x: x[1])
        best_machine = available[0][0]
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions