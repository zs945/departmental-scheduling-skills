def run(skill_state):
    """
    时间跨度自适应采购折衷逻辑：针对每个采购工序，根据候选供应商的采购时间分布，
    若所有时间相同则选成本最低，否则选择时间中位数的供应商，并从中选成本最低者。
    """
    type_list = skill_state['type_list']
    product_library = skill_state['product_library']
    # order_list 仅用于映射，此处不直接使用
    
    unique_types = sorted(list(set(type_list)))
    procurement_plan = []
    
    for p_type in unique_types:
        type_group = []
        instance_count = type_list.count(p_type)
        ops = product_library[p_type]
        procurement_ops = [op for op in ops if op['工序类型'] == 0]
        
        for _ in range(instance_count):
            product_choices = []
            for op in procurement_ops:
                costs = op['单位成本']
                times = op['采购时间']
                if len(set(times)) == 1:
                    # 所有供应商采购时间相同，直接选成本最低
                    chosen = costs.index(min(costs))
                else:
                    # 选择采购时间的中位数供应商，若有多个时间相同则选其中成本最低的
                    sorted_indices = sorted(range(len(times)), key=lambda i: times[i])
                    median_idx = sorted_indices[len(sorted_indices)//2]  # 取下中位数
                    median_time = times[median_idx]
                    candidates = [i for i, t in enumerate(times) if t == median_time]
                    chosen = min(candidates, key=lambda i: costs[i])
                product_choices.append(chosen)
            type_group.append(product_choices)
        procurement_plan.append(type_group)
    
    return procurement_plan