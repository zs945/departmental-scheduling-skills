def run(skill_state):
    type_list = skill_state['type_list']
    product_library = skill_state['product_library']
    order_list = skill_state.get('order_list', [])
    import statistics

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
                if len(costs) == 1:
                    product_choices.append(0)
                    continue

                mean_cost = statistics.mean(costs)
                mean_time = statistics.mean(times)
                std_cost = statistics.stdev(costs) if len(costs) > 1 else 0.0
                std_time = statistics.stdev(times) if len(times) > 1 else 0.0

                eps = 1e-9
                cv_cost = std_cost / (abs(mean_cost) + eps)
                cv_time = std_time / (abs(mean_time) + eps)

                if cv_cost < eps and cv_time < eps:
                    product_choices.append(0)
                    continue

                median_time = statistics.median(times)
                if cv_time > 2.0 * cv_cost:
                    # 时间离散显著更大，选择采购时间最接近中位数的供应商，平局选成本最低
                    best_idx = min(range(len(costs)), key=lambda i: (abs(times[i] - median_time), costs[i]))
                else:
                    # 成本离散占优或两者相当，选择成本最低的供应商，平局选时间最短
                    best_idx = min(range(len(costs)), key=lambda i: (costs[i], times[i]))
                product_choices.append(best_idx)
            type_group.append(product_choices)
        procurement_plan.append(type_group)
    return procurement_plan