def run(skill_state):
    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [
            machine for machine in skill_state.get("idle_machines", [])
            if str(machine).startswith("F")
        ]
    ready_jobs = []
    for raw_job in skill_state.get("ready_jobs", []):
        if "assignable_machines" not in skill_state and int(raw_job.get("op_type", -1)) != 2:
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

    def get_min_slack(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float("inf")
        return min(float(w.get("slack", float("inf"))) for w in windows)

    def get_min_possible_total(job):
        metrics = job.get("machine_metrics", {})
        if not metrics:
            return float("inf")
        return min(float(m["total_time"]) for m in metrics.values())

    any_negative_slack = any(get_min_slack(job) <= 0 for job in ready_jobs)

    can_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event")
    if can_wait and next_event and not any_negative_slack:
        time_gap = next_event.get("time_gap", 0)
        # 新增分支：下一事件临近且换模占用大时保留瓶颈机器
        if time_gap < 2.0:
            for job in ready_jobs:
                metrics = job.get("machine_metrics", {})
                for m in assignable_machines:
                    if m in metrics:
                        setup = float(metrics[m]["setup_time"])
                        proc = float(metrics[m]["processing_time"])
                        if setup > proc:
                            return []
        # 原有安全裕度与潜在增益检查
        all_safe = all(
            get_min_slack(job) > time_gap + get_min_possible_total(job) + 1.0
            for job in ready_jobs
        )
        has_potential_gain = False
        if next_event.get("resource_scope") == "final":
            for job in ready_jobs:
                metrics = job.get("machine_metrics", {})
                if not metrics:
                    continue
                best_total = min(float(m["total_time"]) for m in metrics.values())
                avail_totals = [
                    float(metrics[m]["total_time"]) for m in assignable_machines
                    if m in metrics
                ]
                if avail_totals:
                    min_avail = min(avail_totals)
                    if best_total < min_avail * 0.8:
                        has_potential_gain = True
                        break
        if all_safe and has_potential_gain:
            return []

    ready_jobs.sort(key=lambda j: get_min_slack(j))
    used_machines = set()
    used_jobs = set()
    for job in ready_jobs:
        if job["job_id"] in used_jobs:
            continue
        metrics = job.get("machine_metrics", {})
        available_opts = [m for m in assignable_machines if m in metrics and m not in used_machines]
        if not available_opts:
            continue
        best_machine = min(available_opts, key=lambda m: float(metrics[m]["total_time"]))
        actions.append({"machine": best_machine, "job_id": job["job_id"]})
        used_machines.add(best_machine)
        used_jobs.add(job["job_id"])
    return actions