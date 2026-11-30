def run(skill_state):
    order_state = skill_state["order_state"]
    delivery_options = skill_state["delivery_options"]
    slack = float(order_state["slack"])
    delay_rate = float(order_state["delay_rate"])

    best_mode_id = 0
    minimum_cost = float("inf")
    best_freight_cost = float("inf")
    for option in delivery_options:
        mode_id = int(option["mode_id"])
        transport_time = float(option["transport_time"])
        freight_cost = float(option["freight_cost"])
        lateness = max(0.0, transport_time - slack)
        total_cost = freight_cost + lateness * delay_rate
        
        # Compare with a small tolerance to break ties or near-ties in favor of lower freight_cost
        if total_cost < minimum_cost - 1e-9:  # effectively strict less when no near-tie
            minimum_cost = total_cost
            best_mode_id = mode_id
            best_freight_cost = freight_cost
        elif abs(total_cost - minimum_cost) < 1e-9 and freight_cost < best_freight_cost:
            # If costs are essentially equal, prefer lower freight_cost
            best_mode_id = mode_id
            best_freight_cost = freight_cost
            # No need to update minimum_cost as it's essentially the same

    return {"mode_id": best_mode_id}