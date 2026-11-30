def run(skill_state):
    type_list = skill_state['type_list']
    product_library = skill_state['product_library']
    order_list = skill_state.get('order_list', [])
    unique_types = sorted(list(set(type_list)))
    procurement_plan = []
    for p_type in unique_types:
        type_group = []
        instance_count = type_list.count(p_type)
        for _ in range(instance_count):
            product_choices = []
            ops = product_library[p_type]
            procurement_ops = [op for op in ops if op['工序类型'] == 0]
            for op in procurement_ops:
                costs = op['单位成本']
                times = op['采购时间']
                n = len(costs)
                if n == 1:
                    chosen = 0
                else:
                    sorted_times = sorted(times)
                    if n % 2 == 1:
                        median_time = sorted_times[n // 2]
                    else:
                        median_time = (sorted_times[n // 2 - 1] + sorted_times[n // 2]) / 2.0
                    abs_devs = [abs(t - median_time) for t in times]
                    sorted_devs = sorted(abs_devs)
                    if n % 2 == 1:
                        mad = sorted_devs[n // 2]
                    else:
                        mad = (sorted_devs[n // 2 - 1] + sorted_devs[n // 2]) / 2.0
                    tight_radius = 0.5 * mad
                    tight_indices = [i for i in range(n) if abs_devs[i] <= tight_radius + 1e-9]
                    if tight_indices:
                        best_cost = min(costs[i] for i in tight_indices)
                        chosen = min((idx for idx in tight_indices if costs[idx] == best_cost), key=lambda i: i)
                    else:
                        min_cost, max_cost = min(costs), max(costs)
                        min_time, max_time = min(times), max(times)
                        if max_cost == min_cost and max_time == min_time:
                            chosen = 0
                        else:
                            if max_cost > min_cost:
                                norm_costs = [(c - min_cost) / (max_cost - min_cost) for c in costs]
                            else:
                                norm_costs = [0.0 for _ in costs]
                            if max_time > min_time:
                                norm_times = [(t - min_time) / (max_time - min_time) for t in times]
                            else:
                                norm_times = [0.0 for _ in times]
                            mean_cost = sum(norm_costs) / len(norm_costs)
                            mean_time = sum(norm_times) / len(norm_times)
                            deviations = [abs(nc - mean_cost) + abs(nt - mean_time) for nc, nt in zip(norm_costs, norm_times)]
                            chosen = deviations.index(min(deviations))
                product_choices.append(chosen)
            type_group.append(product_choices)
        procurement_plan.append(type_group)
    return procurement_plan