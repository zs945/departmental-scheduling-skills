"""Current-state department rules. No teacher, schedule or instance ID lookup."""
from collections import Counter
import networkx as nx

KIND = '\u5de5\u5e8f\u7c7b\u578b'
COST = '\u5355\u4f4d\u6210\u672c'
ARRIVAL = '\u91c7\u8d2d\u65f6\u95f4'
OP_ID = '\u5de5\u5e8f\u7f16\u53f7'
PRE = '\u524d\u7f6e\u5de5\u5e8f'
FEATURE_NAMES = ['cost', 'arrival', 'relative_cost', 'relative_arrival', 'cost_premium',
    'arrival_extra', 'type_quantity', 'instance_fraction', 'raw_use_depth', 'supplier_count',
    'mean_supplier_cost', 'mean_supplier_arrival']


def raw_use_depth(operations):
    graph = nx.DiGraph()
    graph.add_nodes_from(str(o[OP_ID]) for o in operations)
    graph.add_edges_from((str(parent), str(o[OP_ID])) for o in operations for parent in o[PRE])
    depth = {}
    for node in nx.topological_sort(graph):
        depth[node] = max((depth[p] + 1 for p in graph.predecessors(node)), default=0)
    return {str(o[OP_ID]): min((depth[c] for c in graph.successors(str(o[OP_ID]))), default=1)
            for o in operations if o[KIND] == 0}


def procurement_options(state):
    amounts = Counter(state['type_list'])
    for product in sorted(amounts):
        operations = state['product_library'][product]
        depths = raw_use_depth(operations)
        raw = [op for op in operations if op[KIND] == 0]
        for instance in range(amounts[product]):
            for op_index, op in enumerate(raw):
                costs, arrivals = op[COST], op[ARRIVAL]
                low_c, high_c = min(costs), max(costs)
                low_t, high_t = min(arrivals), max(arrivals)
                for supplier, (cost, arrival) in enumerate(zip(costs, arrivals)):
                    features = [cost, arrival, (cost-low_c)/max(1e-9, high_c-low_c),
                        (arrival-low_t)/max(1e-9, high_t-low_t), cost-low_c, arrival-low_t,
                        amounts[product], instance/max(1, amounts[product]-1),
                        depths[str(op[OP_ID])], len(costs), sum(costs)/len(costs),
                        sum(arrivals)/len(arrivals)]
                    yield (product, instance, op_index), supplier, features


def predict(tree, vector):
    node = 0
    while tree['left'][node] >= 0:
        node = (tree['left'][node] if vector[tree['feature'][node]] <= tree['threshold'][node]
                else tree['right'][node])
    return tree['value'][node]


def procurement_run(state, tree):
    selected = {}
    for key, supplier, features in procurement_options(state):
        rank = (predict(tree, features), -features[0], -features[1])
        if key not in selected or rank > selected[key][0]:
            selected[key] = (rank, supplier)
    return [[[selected[(p, instance, k)][1] for k, op in enumerate(
        [op for op in state['product_library'][p] if op[KIND] == 0])]
        for instance in range(state['type_list'].count(p))] for p in sorted(set(state['type_list']))]


def dispatch_run(state, rule):
    choices = []
    for job in state['ready_jobs']:
        metrics = [(m, values) for m, values in job['machine_metrics'].items()
                   if m in state['assignable_machines']]
        if metrics:
            choices.append((min(v['processing_time'] for m, v in metrics), job, metrics))
    if not choices:
        return []
    # One action leaves other machines available for later event decisions.
    _, job, metrics = max(choices, key=lambda row: row[0])
    if rule == 'long_work_second_total_single':
        ordered = sorted(metrics, key=lambda row: (row[1]['total_time'], row[1]['processing_time']))
        machine = ordered[min(1, len(ordered)-1)][0]
    elif rule == 'long_work_fast_processing_single':
        machine = min(metrics, key=lambda row: (row[1]['processing_time'], row[1]['setup_time']))[0]
    else:
        raise ValueError('Unknown department rule')
    return [dict(machine=machine, job_id=job['job_id'])]

def run(state):
    return dispatch_run(state, 'long_work_fast_processing_single')
