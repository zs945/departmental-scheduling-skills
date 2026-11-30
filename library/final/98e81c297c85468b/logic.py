def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    if not assignable_machines or not ready_jobs:
        return []

    def task_min_slack(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        return min(float(w.get("slack", float("inf"))) for w in windows)

    pending_jobs = sorted(ready_jobs, key=task_min_slack)

    actions = []
    used_machines = set()
    used_jobs = set()

    for job in pending_jobs:
        if job["job_id"] in used_jobs:
            continue
        mmetrics = job.get("machine_metrics", {})
        available_machines = [m for m in assignable_machines if m not in used_machines and m in mmetrics]
        if not available_machines:
            continue

        windows = job.get("order_windows", [])
        if not windows:
            best_machine = min(available_machines, key=lambda m: mmetrics[m]["total_time"])
        else:
            min_slack = min(float(w.get("slack", float("inf"))) for w in windows)
            def risk(m):
                total_time = mmetrics[m]["total_time"]
                return max(0.0, total_time - min_slack)
            best_machine = min(available_machines, key=lambda m: (risk(m), mmetrics[m]["total_time"]))

        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions