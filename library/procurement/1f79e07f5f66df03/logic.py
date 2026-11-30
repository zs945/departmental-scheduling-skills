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

TREE = {'left': [1, 2, 3, 4, 5, 6, 7, 8, -1, -1, 11, -1, -1, -1, -1, -1, 17, 18, -1, -1, -1, 22, -1, 24, -1, -1, 27, 28, 29, 30, 31, 32, -1, -1, 35, 36, -1, -1, 39, -1, -1, -1, 43, -1, -1, 46, -1, -1, 49, 50, 51, -1, 53, -1, -1, 56, -1, 58, -1, 60, -1, -1, 63, -1, -1], 'right': [26, 21, 16, 15, 14, 13, 10, 9, -1, -1, 12, -1, -1, -1, -1, -1, 20, 19, -1, -1, -1, 23, -1, 25, -1, -1, 48, 45, 42, 41, 34, 33, -1, -1, 38, 37, -1, -1, 40, -1, -1, -1, 44, -1, -1, 47, -1, -1, 62, 55, 52, -1, 54, -1, -1, 57, -1, 59, -1, 61, -1, -1, 64, -1, -1], 'feature': [4, 10, 7, 10, 11, 1, 10, 7, -2, -2, 7, -2, -2, -2, -2, -2, 6, 8, -2, -2, -2, 5, -2, 7, -2, -2, 0, 7, 1, 11, 3, 7, -2, -2, 7, 0, -2, -2, 2, -2, -2, -2, 10, -2, -2, 11, -2, -2, 3, 9, 7, -2, 0, -2, -2, 8, -2, 6, -2, 7, -2, -2, 7, -2, -2], 'threshold': [0.5, 16.625, 0.75, 16.416666984558105, 9.375, 9.5, 14.833333492279053, 0.25, -2.0, -2.0, 0.25, -2.0, -2.0, -2.0, -2.0, -2.0, 2.5, 1.5, -2.0, -2.0, -2.0, 5.5, -2.0, 0.5, -2.0, -2.0, 16.5, 0.75, 8.5, 7.833333253860474, 0.2666666731238365, 0.25, -2.0, -2.0, 0.25, 14.5, -2.0, -2.0, 0.4375, -2.0, -2.0, -2.0, 17.899999618530273, -2.0, -2.0, 9.375, -2.0, -2.0, 0.4166666716337204, 2.5, 0.5, -2.0, 19.0, -2.0, -2.0, 1.5, -2.0, 1.5, -2.0, 0.5, -2.0, -2.0, 0.5, -2.0, -2.0], 'value': [0.3055555555555556, 0.6363636363636364, 0.45, 0.3333333333333333, 0.2727272727272727, 0.2, 0.5, 0.5, 0.0, 1.0, 0.5, 1.0, 0.0, 0.0, 1.0, 1.0, 0.625, 0.25, 0.0, 1.0, 1.0, 0.9230769230769231, 1.0, 0.5, 0.0, 1.0, 0.16, 0.3103448275862069, 0.4444444444444444, 0.6363636363636364, 0.5, 0.5, 0.0, 1.0, 0.5, 0.6666666666666666, 1.0, 0.0, 0.3333333333333333, 0.0, 1.0, 1.0, 0.14285714285714285, 0.0, 1.0, 0.09090909090909091, 0.0, 1.0, 0.06521739130434782, 0.045454545454545456, 0.2, 0.0, 0.5, 1.0, 0.0, 0.02564102564102564, 0.0, 0.14285714285714285, 0.0, 0.5, 1.0, 0.0, 0.5, 0.0, 1.0]}

def run(state):
    return procurement_run(state, TREE)
