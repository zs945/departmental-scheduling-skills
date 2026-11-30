def run(skill_state):
    """
    基于归一化理想点距离的采购初始化逻辑
    """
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
                min_cost, max_cost = min(costs), max(costs)
                min_time, max_time = min(times), max(times)
                # 归一化成本和时间的极差
                if max_cost == min_cost:
                    cost_norm = [0.0] * n
                else:
                    cost_norm = [(c - min_cost) / (max_cost - min_cost) for c in costs]
                if max_time == min_time:
                    time_norm = [0.0] * n
                else:
                    time_norm = [(t - min_time) / (max_time - min_time) for t in times]
                # 计算到理想点(0,0)的欧氏距离
                distances = [(cost_norm[i]**2 + time_norm[i]**2)**0.5 for i in range(n)]
                chosen = distances.index(min(distances))
                product_choices.append(chosen)

            type_group.append(product_choices)

        procurement_plan.append(type_group)

    return procurement_plan