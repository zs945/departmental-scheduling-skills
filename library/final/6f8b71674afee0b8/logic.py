def run(skill_state):
    assignable_machines = skill_state.get("assignable_machines")
    if assignable_machines is None:
        assignable_machines = [m for m in skill_state.get("idle_machines", []) if str(m).startswith("F")]
    ready_jobs_raw = skill_state.get("ready_jobs", [])
    ready_jobs = []
    for raw_job in ready_jobs_raw:
        job = dict(raw_job)
        if "machine_metrics" not in job:
            options = job.get("machine_options", [])
            times = job.get("processing_times", [])
            mm = {}
            for idx, m in enumerate(options):
                if idx < len(times):
                    t = float(times[idx])
                    mm[m] = {"processing_time": t, "setup_time": 0.0, "total_time": t}
            job["machine_metrics"] = mm
        ready_jobs.append(job)
    current_time = float(skill_state.get("current_time", 0.0))
    can_wait = skill_state.get("can_strategically_wait", False)
    next_event = skill_state.get("next_event", {})
    if not ready_jobs or not assignable_machines:
        return []
    def get_slack(job):
        windows = job.get("order_windows", [])
        if not windows:
            return float('inf')
        return min(float(w.get("slack", float('inf'))) for w in windows)
    def is_tail(job):
        windows = job.get("order_windows", [])
        if not windows:
            return True  # 无信息时保守视为尾件
        return int(windows[0].get("other_product_units", 1)) == 0
    has_negative = any(get_slack(j) < 0 for j in ready_jobs)
    n_jobs = len(ready_jobs)
    n_machines = len(assignable_machines)
    if n_jobs > n_machines:
        # 任务多于机器，按slack升序选前n_machines个紧急任务
        sorted_jobs = sorted(ready_jobs, key=get_slack)
        selected_jobs = sorted_jobs[:n_machines]
        n_jobs = n_machines
        ready_jobs = selected_jobs  # 覆盖ready_jobs用于分配
    import itertools
    # 处理单作业情况
    if n_jobs == 1 and not has_negative:
        job = ready_jobs[0]
        slack = get_slack(job)
        tail = is_tail(job)
        delay_allowed = False
        if can_wait and not tail and slack != float('inf'):
            if next_event and next_event.get("event_type") == "Machine_Finished" and next_event.get("resource_scope") == "sub":
                delay_allowed = True
        feasible_machines = []
        for m in assignable_machines:
            if m in job.get("machine_metrics", {}):
                comp = current_time + job["machine_metrics"][m]["total_time"]
                if slack == float('inf') or comp <= current_time + slack - 6.0:
                    feasible_machines.append((m, comp))
        if not feasible_machines:
            # 无完全可行机器，选最快
            best_m = min(assignable_machines, key=lambda m: current_time + job["machine_metrics"][m]["total_time"] if m in job["machine_metrics"] else float('inf'))
            return [{"machine": best_m, "job_id": job["job_id"]}]
        if delay_allowed:
            best_m = max(feasible_machines, key=lambda x: x[1])[0]
        else:
            best_m = min(feasible_machines, key=lambda x: x[1])[0]
        return [{"machine": best_m, "job_id": job["job_id"]}]
    # 紧急或多作业（包括n_jobs==1且负slack时进入多作业统一处理，单作业负slack也走多作业枚举）
    best_actions = None
    best_primary = float('inf')
    best_secondary = float('inf')
    best_tertiary = float('-inf')
    found_feasible = False
    for perm in itertools.permutations(assignable_machines, n_jobs):
        feasible = True
        completions = []
        for idx, job in enumerate(ready_jobs):
            machine = perm[idx]
            mm = job.get("machine_metrics", {})
            if machine not in mm:
                feasible = False
                break
            completions.append(current_time + mm[machine]["total_time"])
        if not feasible:
            continue
        slack_ok = True
        if not has_negative:
            for idx, comp in enumerate(completions):
                slack = get_slack(ready_jobs[idx])
                if slack != float('inf') and comp > current_time + slack - 6.0:
                    slack_ok = False
                    break
        if slack_ok:
            found_feasible = True
        else:
            continue  # skip non-feasible when feasible solutions exist
        max_comp = max(completions)
        sum_comp = sum(completions)
        if has_negative:
            primary = max_comp
            secondary = -sum_comp
            tertiary = 0
        else:
            cost_metric = n_jobs * max_comp - sum_comp
            primary = cost_metric
            secondary = max_comp
            tertiary = sum_comp
        if (best_actions is None or primary < best_primary or
            (primary == best_primary and secondary < best_secondary) or
            (primary == best_primary and secondary == best_secondary and tertiary > best_tertiary)):
            best_primary = primary
            best_secondary = secondary
            best_tertiary = tertiary
            best_actions = [{"machine": perm[i], "job_id": ready_jobs[i]["job_id"]} for i in range(n_jobs)]
    if best_actions is None:
        # 无完全feasible方案，退化为不考虑slack约束，最小化max_comp
        for perm in itertools.permutations(assignable_machines, n_jobs):
            feasible = True
            completions = []
            for idx, job in enumerate(ready_jobs):
                machine = perm[idx]
                mm = job.get("machine_metrics", {})
                if machine not in mm:
                    feasible = False
                    break
                completions.append(current_time + mm[machine]["total_time"])
            if not feasible:
                continue
            max_comp = max(completions)
            if best_actions is None or max_comp < best_primary:
                best_primary = max_comp
                best_actions = [{"machine": perm[i], "job_id": ready_jobs[i]["job_id"]} for i in range(n_jobs)]
    return best_actions if best_actions else []
