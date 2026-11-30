def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    used_machines = set()
    used_jobs = set()

    def job_priority(job):
        deadline_state = job.get("deadline_state") or {}
        slack = deadline_state.get("slack")
        if slack is None:
            slack = float("inf")
        delay_rate = deadline_state.get("delay_rate", 0.0)
        downstream_shortage = job.get("downstream_shortage", 0)
        return (slack, -delay_rate, -downstream_shortage)

    sorted_jobs = sorted(ready_jobs, key=job_priority)

    for job in sorted_jobs:
        if job["job_id"] in used_jobs:
            continue
        machine_metrics = job.get("machine_metrics", {})
        available_machines = [
            m for m in assignable_machines
            if m in machine_metrics and m not in used_machines
        ]
        if not available_machines:
            continue

        slack = job_priority(job)[0]   
        shortage = job.get("downstream_shortage", 0)

        if shortage == 0 and len(available_machines) > 1:
            sorted_by_time = sorted(available_machines, key=lambda m: machine_metrics[m]["total_time"])
            if len(sorted_by_time) >= 2:
                second_fastest = sorted_by_time[1]
                if machine_metrics[second_fastest]["total_time"] <= slack:
                    best_machine = second_fastest
                else:
                    best_machine = sorted_by_time[0]
            else:
                best_machine = sorted_by_time[0]
        else:
            best_machine = min(available_machines, key=lambda m: machine_metrics[m]["total_time"])

        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions