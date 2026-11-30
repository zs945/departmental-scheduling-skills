def run(skill_state):
    order_state = skill_state["order_state"]
    delivery_options = skill_state["delivery_options"]
    slack = float(order_state["slack"])
    delay_rate = float(order_state["delay_rate"])

    best_mode_id = 0
    minimum_cost = float("inf")
    for option in delivery_options:
        mode_id = int(option["mode_id"])
        transport_time = float(option["transport_time"])
        freight_cost = float(option["freight_cost"])
        lateness = max(0.0, transport_time - slack)
        total_cost = freight_cost + lateness * delay_rate
        if total_cost < minimum_cost:
            minimum_cost = total_cost
            best_mode_id = mode_id

    return {"mode_id": best_mode_id}