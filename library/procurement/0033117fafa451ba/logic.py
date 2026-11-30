"""Order-paced supplier choices from observable demand and operation graphs."""
from graphlib import TopologicalSorter
from itertools import product

TIME_VALUE_FRACTION = 0.125


def kit_pressure(operations, ordered, choices):
    selected = iter(choices)
    ends = {}
    sub_pressure = 0.0
    direct_material_wait = 0.0
    for key in ordered:
        op = operations[key]
        if op['\u5de5\u5e8f\u7c7b\u578b'] == 0:
            ends[key] = op['\u91c7\u8d2d\u65f6\u95f4'][next(selected)]
            continue
        predecessors = [str(value) for value in op['\u524d\u7f6e\u5de5\u5e8f']]
        ready = max((ends[pre] for pre in predecessors), default=0.0)
        ends[key] = ready + min(op['\u52a0\u5de5\u65f6\u95f4'])
        if op['\u5de5\u5e8f\u7c7b\u578b'] == 1:
            sub_pressure += ready
        else:
            assembled = [ends[pre] for pre in predecessors
                         if operations[pre]['\u5de5\u5e8f\u7c7b\u578b'] != 0]
            direct_material_wait += max(0.0, ready-max(assembled, default=0.0))
    return sub_pressure + direct_material_wait


def run(state):
    orders = {row['order_id']: row for row in state['order_progress']}
    now = state['current_time']
    earliest_slack = min(max(0.0, row['due_date']-now) for row in orders.values())
    plans = {p: [] for p in sorted(set(state['type_list']))}
    alternatives = {}
    for p in plans:
        ops = state['product_library'][p]
        operations = {str(op['\u5de5\u5e8f\u7f16\u53f7']): op for op in ops}
        ordered = list(TopologicalSorter({key: [str(pre) for pre in op['\u524d\u7f6e\u5de5\u5e8f']]
                                         for key, op in operations.items()}).static_order())
        raw = [op for op in ops if op['\u5de5\u5e8f\u7c7b\u578b'] == 0]
        raw_keys = [str(op['\u5de5\u5e8f\u7f16\u53f7']) for op in raw]
        alternatives[p] = []
        for choices in product(*(range(len(op['\u5355\u4f4d\u6210\u672c'])) for op in raw)):
            price = sum(op['\u5355\u4f4d\u6210\u672c'][choice] for op, choice in zip(raw, choices))
            by_key = dict(zip(raw_keys, choices))
            in_order = [by_key[key] for key in ordered if operations[key]['\u5de5\u5e8f\u7c7b\u578b'] == 0]
            pressure = kit_pressure(operations, ordered, in_order)
            alternatives[p].append((price, pressure, choices))
    for p, order_id in zip(state['type_list'], state['order_list']):
        order = orders[order_id]
        slack = max(0.0, order['due_date']-now)
        urgency = earliest_slack/slack if slack else 1.0
        time_value = TIME_VALUE_FRACTION * order['delay_cost_rate'] * urgency
        selected = min(alternatives[p], key=lambda row: (
            row[0]+time_value*row[1], row[0], row[1], row[2]))
        plans[p].append(list(selected[2]))
    return [plans[p] for p in sorted(plans)]
