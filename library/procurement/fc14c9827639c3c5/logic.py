def run(skill_state):
    """
    基于成本与时间双向遗憾值最小化的采购初始化逻辑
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
                # 找到最小成本和最短时间作为理想基准
                min_cost = min(costs)
                min_time = min(times)

                best_index = -1
                best_regret = float('inf')
                # 遍历每个供应商，计算双向遗憾
                for i in range(len(costs)):
                    cost = costs[i]
                    time = times[i]
                    # 防止除零，通常成本和时间为正
                    regret_cost = (cost - min_cost) / min_cost if min_cost != 0 else cost
                    regret_time = (time - min_time) / min_time if min_time != 0 else time
                    # 取双向遗憾的最大值作为综合遗憾
                    max_regret = max(regret_cost, regret_time)
                    # 选择综合遗憾最小的，如果并列则选成本更低的
                    if max_regret < best_regret or (max_regret == best_regret and cost < costs[best_index]):
                        best_regret = max_regret
                        best_index = i

                product_choices.append(best_index)

            type_group.append(product_choices)

        procurement_plan.append(type_group)

    return procurement_plan