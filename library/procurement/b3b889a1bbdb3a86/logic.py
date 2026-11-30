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
                max_cost = max(costs)
                min_time = min(times)
                max_time = max(times)
                cost_range = max_cost - min_cost if max_cost != min_cost else 1
                time_range = max_time - min_time if max_time != min_time else 1
                regrets = []
                for c, t in zip(costs, times):
                    r_cost = (c - min_cost) / cost_range
                    r_time = (t - min_time) / time_range
                    regret = r_cost + r_time
                    regrets.append(regret)
                chosen = regrets.index(min(regrets))
                product_choices.append(chosen)
            type_group.append(product_choices)
        procurement_plan.append(type_group)
    return procurement_plan