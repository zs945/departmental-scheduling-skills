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
                c_min = min(costs)
                c_max = max(costs)
                t_min = min(times)
                t_max = max(times)
                best_idx = 0
                best_score = float('inf')
                for i in range(len(costs)):
                    if c_max == c_min and t_max == t_min:
                        score = 0.0
                    elif c_max == c_min:
                        score = (times[i] - t_min) / (t_max - t_min)
                    elif t_max == t_min:
                        score = (costs[i] - c_min) / (c_max - c_min)
                    else:
                        norm_cost = (costs[i] - c_min) / (c_max - c_min)
                        norm_time = (times[i] - t_min) / (t_max - t_min)
                        score = 0.5 * norm_cost + 0.5 * norm_time
                    if score < best_score:
                        best_score = score
                        best_idx = i
                product_choices.append(best_idx)
            type_group.append(product_choices)
        procurement_plan.append(type_group)
    return procurement_plan