def run(skill_state):
    order_state = skill_state["order_state"]
    delivery_options = skill_state["delivery_options"]
    slack = float(order_state["slack"])
    delay_rate = float(order_state["delay_rate"])

    best_mode_id = None
    minimum_cost = float("inf")
    best_transport_time = float("inf")

    if not delivery_options:
        return {"mode_id": 0}

    for option in delivery_options:
        mode_id = int(option["mode_id"])
        transport_time = float(option["transport_time"])
        freight_cost = float(option["freight_cost"])
        lateness = max(0.0, transport_time - slack)
        total_cost = freight_cost + lateness * delay_rate

        if total_cost < minimum_cost - 1e-12:
            minimum_cost = total_cost
            best_mode_id = mode_id
            best_transport_time = transport_time
        elif abs(total_cost - minimum_cost) <= 1e-12:
            if transport_time < best_transport_time:
                best_mode_id = mode_id
                best_transport_time = transport_time

    if best_mode_id is None:
        best_mode_id = delivery_options[0]["mode_id"]

    return {"mode_id": best_mode_id}