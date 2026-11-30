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
                # 如果只有一个供应商，直接选0
                if len(costs) == 1:
                    product_choices.append(0)
                    continue
                min_cost = min(costs)
                max_cost = max(costs)
                min_time = min(times)
                max_time = max(times)
                # 如果成本全相同，选最快
                if min_cost == max_cost:
                    chosen = times.index(min_time)
                # 如果时间全相同，选最便宜
                elif min_time == max_time:
                    chosen = costs.index(min_cost)
                else:
                    # 计算归一化得分
                    best_score = float('inf')
                    best_idx = 0
                    for i in range(len(costs)):
                        norm_cost = (costs[i] - min_cost) / (max_cost - min_cost)
                        norm_time = (times[i] - min_time) / (max_time - min_time)
                        score = norm_cost + norm_time
                        if score < best_score:
                            best_score = score
                            best_idx = i
                    chosen = best_idx
                product_choices.append(chosen)
            type_group.append(product_choices)
        procurement_plan.append(type_group)

    return procurement_plan