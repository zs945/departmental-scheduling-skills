def run(skill_state):
    import logging
    logger = logging.getLogger(__name__)
    type_list = skill_state['type_list']
    product_library = skill_state['product_library']
    procurement_contexts = skill_state.get('procurement_contexts', [])
    unique_types = sorted(list(set(type_list)))
    procurement_plan = []
    for p_type in unique_types:
        type_indices = [i for i, t in enumerate(type_list) if t == p_type]
        type_instances = []
        for idx in type_indices:
            context = procurement_contexts[idx] if idx < len(procurement_contexts) else {}
            marginal_value = context.get('marginal_time_value', 0.0)
            ops = product_library[p_type]
            procurement_ops = [op for op in ops if op.get('工序类型') == 0]
            instance_choices = []
            for op in procurement_ops:
                costs = op['单位成本']
                times = op['采购时间']
                scores = [cost + marginal_value * time for cost, time in zip(costs, times)]
                chosen = scores.index(min(scores))
                instance_choices.append(chosen)
            type_instances.append(instance_choices)
        procurement_plan.append(type_instances)
    return procurement_plan