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