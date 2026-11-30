def run(skill_state):
    type_list = skill_state['type_list']
    product_library = skill_state['product_library']
    order_list = skill_state.get('order_list', [])
    unique_types = sorted(list(set(type_list)))
    procurement_plan = []
    for p_type in unique_types:
        type_group = []
        instance_count = type_list.count(p_type)
        ops = product_library[p_type]
        procurement_ops = [op for op in ops if op['工序类型'] == 0]
        chosen_suppliers = []
        for op in procurement_ops:
            costs = op['单位成本']
            times = op['采购时间']
            n = len(costs)
            points = [(costs[i], times[i]) for i in range(n)]
            min_cost = min(costs)
            max_cost = max(costs)
            min_time = min(times)
            max_time = max(times)
            cost_range = max_cost - min_cost if max_cost > min_cost else 1e-9
            time_range = max_time - min_time if max_time > min_time else 1e-9
            pareto_indices = []
            for i in range(n):
                ci, ti = points[i]
                dominated = False
                for j in range(n):
                    cj, tj = points[j]
                    if (cj <= ci and tj <= ti) and (cj < ci or tj < ti):
                        dominated = True
                        break
                if not dominated:
                    pareto_indices.append(i)
            best_idx = pareto_indices[0]
            best_score = float('inf')
            for i in pareto_indices:
                ci, ti = points[i]
                norm_cost = (ci - min_cost) / cost_range
                norm_time = (ti - min_time) / time_range
                score = norm_cost + norm_time
                if score < best_score:
                    best_score = score
                    best_idx = i
            chosen_suppliers.append(best_idx)
        for _ in range(instance_count):
            type_group.append(chosen_suppliers[:])
        procurement_plan.append(type_group)
    return procurement_plan