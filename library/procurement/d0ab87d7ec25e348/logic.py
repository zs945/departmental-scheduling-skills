"""Supplier tradeoffs derived from dynamic instance demand and operation stages."""
from collections import Counter

OBJECTIVE = 'staged'
PARAMETER = 8.0
KIND = '\u5de5\u5e8f\u7c7b\u578b'
COST = '\u5355\u4f4d\u6210\u672c'
ARRIVAL = '\u91c7\u8d2d\u65f6\u95f4'
OP_ID = '\u5de5\u5e8f\u7f16\u53f7'
PRE = '\u524d\u7f6e\u5de5\u5e8f'

def kit_plan(operations, weight):
    alternatives = []
    for threshold in sorted({t for op in operations for t in op[ARRIVAL]}):
        choices = []
        for op in operations:
            eligible = [i for (i, t) in enumerate(op[ARRIVAL]) if t <= threshold]
            if not eligible:
                break
            choices.append(min(eligible, key=lambda i: (op[COST][i], op[ARRIVAL][i], i)))
        if len(choices) != len(operations):
            continue
        cost = sum((op[COST][i] for (op, i) in zip(operations, choices)))
        times = [op[ARRIVAL][i] for (op, i) in zip(operations, choices)]
        ready = max(times, default=0.0)
        spread = ready - min(times, default=0.0)
        alternatives.append(((cost + weight * ready, spread, cost, choices), choices))
    if not operations:
        return []
    return min(alternatives, key=lambda row: row[0])[1]


def raw_depths(operations):
    nodes = {str(op[OP_ID]): op for op in operations}
    depths = {}
    def visit(key, active):
        if key in depths:
            return depths[key]
        if key in active:
            raise ValueError('Cyclic operation catalog')
        parents = [str(k) for k in nodes[key].get(PRE, [])]
        depths[key] = 0 if nodes[key][KIND] == 0 else 1 + max(
            (visit(p, active | {key}) for p in parents), default=0)
        return depths[key]
    for key in nodes:
        visit(key, set())
    return {key: min((depths[k] for k, op in nodes.items() if key in
                     [str(p) for p in op.get(PRE, [])]), default=1)
            for key, op in nodes.items() if op[KIND] == 0}


def run(skill_state):
    types, orders = skill_state['type_list'], skill_state['order_list']
    if len(types) != len(orders):
        raise ValueError('Product and order instance axes differ')
    library = skill_state['product_library']
    demanded = sorted(set(types))
    plans = {}
    counts = Counter(types)
    for product in demanded:
        ops = [op for op in library[product] if op[KIND] == 0]
        positions = [i for i, p in enumerate(types) if p == product]
        depths = raw_depths(library[product]) if OBJECTIVE == 'staged' else {}
        instances = []
        for rank, position in enumerate(positions):
            if OBJECTIVE == 'kit':
                choices = kit_plan(ops, PARAMETER)
            elif OBJECTIVE == 'wave':
                first = rank < min(int(PARAMETER), counts[product])
                choices = kit_plan(ops, 12. if first else .25)
            elif OBJECTIVE == 'staged':
                choices = [min(range(len(op[COST])), key=lambda i: (
                    op[COST][i] + PARAMETER / depths[str(op[OP_ID])] * op[ARRIVAL][i],
                    op[ARRIVAL][i], i)) for op in ops]
            else:
                choices = [min(range(len(op[COST])), key=lambda i: (op[COST][i], op[ARRIVAL][i], i))
                           for op in ops]
            instances.append(choices)
        plans[product] = instances
    if OBJECTIVE == 'budget':
        operations = {p: [op for op in library[p] if op[KIND] == 0] for p in demanded}
        base_cost = sum(op[COST][choice] for p in demanded for choices in plans[p]
                        for op, choice in zip(operations[p], choices))
        remaining = base_cost * PARAMETER
        while remaining > 1e-9:
            upgrades = []
            for p in demanded:
                for instance, choices in enumerate(plans[p]):
                    for k, (op, old) in enumerate(zip(operations[p], choices)):
                        for new in range(len(op[COST])):
                            premium = op[COST][new] - op[COST][old]
                            saved = op[ARRIVAL][old] - op[ARRIVAL][new]
                            if 0. < premium <= remaining + 1e-9 and saved > 0.:
                                upgrades.append(((-saved / premium, -saved, p, instance, k, new), premium))
            if not upgrades:
                break
            (_, _, p, instance, k, new), premium = min(upgrades, key=lambda u: u[0])
            plans[p][instance][k] = new
            remaining -= premium
    return [plans[p] for p in demanded]
