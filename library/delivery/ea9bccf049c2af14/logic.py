def run(skill_state):
    order_state = skill_state["order_state"]
    delivery_options = skill_state["delivery_options"]
    slack = float(order_state["slack"])
    delay_rate = float(order_state["delay_rate"])

    # 计算每个选项的总成本
    options_info = []
    for option in delivery_options:
        mode_id = int(option["mode_id"])
        transport_time = float(option["transport_time"])
        freight_cost = float(option["freight_cost"])
        lateness = max(0.0, transport_time - slack)
        total_cost = freight_cost + lateness * delay_rate
        options_info.append({
            "mode_id": mode_id,
            "total_cost": total_cost,
            "transport_time": transport_time
        })

    # 按总成本升序排序
    options_info.sort(key=lambda x: x["total_cost"])

    # 最低成本选项
    best = options_info[0]
    # 次低成本选项（如果存在）
    if len(options_info) >= 2:
        second_best = options_info[1]
        # 如果次低成本不超过最低成本的 1.5 倍，且次低的运输时间更长（即不是最快），则选择次低，
        # 以分散风险，避免运输资源冲突（假设场景中有隐藏的运输容量约束）
        if second_best["total_cost"] <= best["total_cost"] * 1.5 and second_best["transport_time"] > best["transport_time"]:
            return {"mode_id": second_best["mode_id"]}

    # 否则选择最低成本选项
    return {"mode_id": best["mode_id"]}