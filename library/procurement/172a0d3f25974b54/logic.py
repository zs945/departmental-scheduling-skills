def run(skill_state):
    type_list = skill_state['type_list']
    product_library = skill_state['product_library']
    order_list = skill_state.get('order_list', [])
    # ------ 第一阶段：计算全局时间折算系数 lambda ----------
    all_cost_time_pairs = []  # 每个元素为 (costs, times) 元组
    for p_type in set(type_list):
        ops = product_library[p_type]
        procurement_ops = [op for op in ops if op['工序类型'] == 0]
        for op in procurement_ops:
            costs = op['单位成本']
            times = op['采购时间']
            if len(costs) >= 2:
                all_cost_time_pairs.append((costs, times))
    lambdas = []
    for costs, times in all_cost_time_pairs:
        n = len(costs)
        sum_x = sum(times)
        sum_y = sum(costs)
        sum_xy = sum(x * y for x, y in zip(times, costs))
        sum_x2 = sum(x * x for x in times)
        denom = n * sum_x2 - sum_x * sum_x
        if denom == 0:
            continue
        a = (n * sum_xy - sum_x * sum_y) / denom
        if a < 0:  # 时间越长成本越低，时间价值为正
            lambdas.append(-a)
    if lambdas:
        lambda_global = sum(lambdas) / len(lambdas)
    else:
        lambda_global = 0.0
    # ------ 第二阶段：基于 lambda 选择供应商 ----------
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
                best_index = -1
                best_adj = float('inf')
                best_time = float('inf')
                for i in range(len(costs)):
                    adj = costs[i] + lambda_global * times[i]
                    if adj < best_adj or (adj == best_adj and times[i] < best_time):
                        best_adj = adj
                        best_index = i
                        best_time = times[i]
                if best_index == -1:  # 安全网
                    best_index = costs.index(min(costs))
                product_choices.append(best_index)
            type_group.append(product_choices)
        procurement_plan.append(type_group)
    return procurement_plan