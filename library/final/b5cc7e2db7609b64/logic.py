def run(skill_state):
    assignable_machines = skill_state["assignable_machines"]
    ready_jobs = skill_state["ready_jobs"]

    actions = []
    pending_jobs = list(ready_jobs)
    used_machines = set()
    used_jobs = set()

    def best_window(job):
        windows = job.get("order_windows", [])
        if not windows:
            return (float("inf"), 0.0, float("inf"), float("inf"))
        return min(
            (
                float(window.get("slack", float("inf"))),
                -float(window.get("delay_rate", 0.0)),
                int(window.get("other_product_units", 0)),
                int(window.get("product_units", 0)),
            )
            for window in windows
        )

    def compute_cost(total_time, slack, delay_rate):
        if total_time + 18 <= slack:
            return 40.0
        else:
            delay = max(0.0, total_time + 6 - slack)
            return 120.0 + delay * delay_rate

    while True:
        candidates = []
        for job in pending_jobs:
            if job["job_id"] in used_jobs:
                continue
            avail_machines = [m for m in assignable_machines
                              if m not in used_machines
                              and m in job.get("machine_metrics", {})]
            if not avail_machines:
                continue
            windows = job.get("order_windows", [])
            if not windows:
                # 无窗口的任务，urgency=0，后续分配时用最快机器
                candidates.append((0.0, best_window(job), job, None))
                continue
            best_cost = float('inf')
            best_machine = None
            for m in avail_machines:
                total_time = float(job["machine_metrics"][m]["total_time"])
                max_win_cost = 0.0
                for w in windows:
                    slack = float(w.get("slack", float('inf')))
                    delay_rate = float(w.get("delay_rate", 20.0))
                    cost = compute_cost(total_time, slack, delay_rate)
                    if cost > max_win_cost:
                        max_win_cost = cost
                if max_win_cost < best_cost:
                    best_cost = max_win_cost
                    best_machine = m
            if best_cost < float('inf'):
                candidates.append((best_cost, best_window(job), job, best_machine))

        if not candidates:
            break

        # 按urgency降序，urgency相同时按best_window升序（更小的slack优先）
        candidates.sort(key=lambda x: (-x[0], x[1]))
        chosen = candidates[0]
        job = chosen[2]
        best_m = chosen[3]

        if best_m is None:
            # 无窗口任务：选当前可用机器中total_time最小的
            avail_machines = [m for m in assignable_machines
                              if m not in used_machines
                              and m in job.get("machine_metrics", {})]
            if not avail_machines:
                continue
            best_m = min(avail_machines,
                         key=lambda m: float(job["machine_metrics"][m]["total_time"]))

        actions.append({"machine": best_m, "job_id": job["job_id"]})
        used_machines.add(best_m)
        used_jobs.add(job["job_id"])
        pending_jobs = [j for j in pending_jobs if j["job_id"] not in used_jobs]

    return actions