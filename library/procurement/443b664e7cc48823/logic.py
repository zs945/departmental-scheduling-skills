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
                min_cost = min(costs)
                min_time = min(times)
                epsilon = 1e-9
                best_score = float('inf')
                best_idx = 0
                for i in range(len(costs)):
                    rel_cost = (costs[i] - min_cost) / (min_cost + epsilon)
                    rel_time = (times[i] - min_time) / (min_time + epsilon)
                    score = rel_cost + rel_time
                    if score < best_score:
                        best_score = score
                        best_idx = i
                    elif score == best_score:
                        if costs[i] < costs[best_idx]:
                            best_idx = i
                product_choices.append(best_idx)
            type_group.append(product_choices)
        procurement_plan.append(type_group)
    return procurement_plan