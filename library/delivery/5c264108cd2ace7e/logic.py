def run(skill_state):
    if not isinstance(skill_state, dict):
        raise ValueError("Invalid skill_state")
    order_state = skill_state.get("order_state")
    if not order_state or not isinstance(order_state, dict):
        raise ValueError("order_state missing or invalid")
    delivery_options = skill_state.get("delivery_options")
    if not delivery_options or not isinstance(delivery_options, list):
        raise ValueError("delivery_options missing or invalid")
    
    slack = float(order_state.get("slack", 0.0))
    delay_rate = float(order_state.get("delay_rate", 0.0))
    
    best_mode_id = None
    minimum_cost = float("inf")
    best_transport_time = float("inf")
    
    for option in delivery_options:
        if not isinstance(option, dict):
            continue
        mode_id = option.get("mode_id")
        if mode_id is None:
            continue
        transport_time = float(option.get("transport_time", float("inf")))
        freight_cost = float(option.get("freight_cost", float("inf")))
        
        lateness = max(0.0, transport_time - slack)
        total_cost = freight_cost + lateness * delay_rate
        
        if total_cost < minimum_cost - 1e-9 or (abs(total_cost - minimum_cost) <= 1e-9 and transport_time < best_transport_time):
            minimum_cost = total_cost
            best_mode_id = mode_id
            best_transport_time = transport_time
    
    if best_mode_id is None:
        if delivery_options:
            best_mode_id = delivery_options[0].get("mode_id", 0)
        else:
            best_mode_id = 0
    
    return {"mode_id": best_mode_id}