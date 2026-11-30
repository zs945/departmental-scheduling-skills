def run(skill_state):
    """
    纯粹的成本优先采购初始化逻辑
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
                # 基础规则：选择单位采购成本最低的供应商。
                chosen = op['单位成本'].index(min(op['单位成本']))
                product_choices.append(chosen)

            type_group.append(product_choices)

        procurement_plan.append(type_group)

    return procurement_plan
