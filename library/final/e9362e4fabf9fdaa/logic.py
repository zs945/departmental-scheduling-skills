def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    def job_urgency_key(job):
        windows = job.get("order_windows", [])
        if not windows:
            return (1, 1, float("inf"), 0.0, "")
        best = None
        best_urgency = (float("inf"), float("inf"), float("inf"), 0.0, "")
        for w in windows:
            pu = int(w.get("product_units", 0))
            ou = int(w.get("other_product_units", 0))
            slack = float(w.get("slack", float("inf")))
            delay_rate = float(w.get("delay_rate", 0.0))
            if pu <= 1 and ou == 0:
                cat = 0
            elif ou == 0:
                cat = 1
            else:
                cat = 2
            urgency = (cat, slack, -delay_rate, ou, pu, str(job["job_id"]))
            if urgency < best_urgency:
                best_urgency = urgency
                best = w
        return best_urgency

    sorted_jobs = sorted(pending_jobs, key=job_urgency_key)

    for job in sorted_jobs:
        available_machines = [m for m in assignable_machines if m not in used_machines and m in job.get("machine_metrics", {})]
        if not available_machines:
            continue

        windows = job.get("order_windows", [])
        if not windows:
            best_machine = min(available_machines, key=lambda m: job["machine_metrics"][m]["total_time"])
        else:
            def select_eval_window(windows):
                return min(windows, key=lambda w: (float(w.get("slack", float("inf"))), int(w.get("other_product_units", 0))))
            best_window = select_eval_window(windows)
            slack = float(best_window.get("slack", float("inf")))
            delay_rate = float(best_window.get("delay_rate", 0.0))

            def machine_delay_cost(machine):
                total_time = job["machine_metrics"][machine]["total_time"]
                lateness = max(0.0, total_time - slack)
                return lateness * delay_rate

            best_machine = min(available_machines, key=lambda m: (machine_delay_cost(m), job["machine_metrics"][m]["total_time"]))

        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])

    return actions