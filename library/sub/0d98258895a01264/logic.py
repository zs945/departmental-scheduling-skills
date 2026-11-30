"""Preloaded Pareto-derived rules: current department observations only."""
import re
import networkx as nx

ROLE = 'sub'
STYLE = 'delay'
MODEL = {'left': [1, 2, 3, 4, -1, -1, 7, -1, -1, 10, 11, -1, -1, -1, 15, 16, 17, -1, -1, 20, -1, -1, 23, 24, -1, -1, 27, -1, -1], 'right': [14, 9, 6, 5, -1, -1, 8, -1, -1, 13, 12, -1, -1, -1, 22, 19, 18, -1, -1, 21, -1, -1, 26, 25, -1, -1, 28, -1, -1], 'feature': [11, 0, 2, 11, -2, -2, 4, -2, -2, 4, 6, -2, -2, -2, 2, 11, 0, -2, -2, 2, -2, -2, 9, 2, -2, -2, 6, -2, -2], 'threshold': [5.5, 5.666666746139526, 10.616666793823242, 2.5, -2.0, -2.0, 1.0668373107910156, -2.0, -2.0, 1.4872881174087524, 46.59000015258789, -2.0, -2.0, -2.0, 12.233333110809326, 7.5, 3.666666626930237, -2.0, -2.0, 8.050000190734863, -2.0, -2.0, 13.5, 14.766666889190674, -2.0, -2.0, 70.32888793945312, -2.0, -2.0], 'value': [0.5764857072635545, 0.7021940927496912, 0.6024617853098163, 0.7329980453725354, 0.8662676077619016, 0.5050920859280142, 0.40403658040468976, 0.24804926333855873, 0.7937027058668049, 0.7940035990557845, 0.8019503968273266, 0.8253153579868218, 0.5782207293876438, 0.0, 0.4233598876959163, 0.5194899636202464, 0.6521881019121503, 0.0, 0.7280550158533203, 0.4422962972329345, 0.5830166285264897, 0.2811782802169358, 0.25603546671022853, 0.11015862851766119, 0.17451631459273617, 0.0, 0.5187023487994022, 0.5704061983227435, 0.0]}
CARD_MODEL = {'left': [1, 2, 3, -1, -1, 6, -1, -1, 9, 10, -1, -1, 13, -1, -1], 'right': [8, 5, 4, -1, -1, 7, -1, -1, 12, 11, -1, -1, 14, -1, -1], 'feature': [4, 3, 2, -2, -2, 1, -2, -2, 3, 1, -2, -2, 4, -2, -2], 'threshold': [10.616666793823242, 11.03333330154419, 77.83999633789062, -2.0, -2.0, 1.5, -2.0, -2.0, 14.46666669845581, 2.5, -2.0, -2.0, 15.672221660614014, -2.0, -2.0], 'value': [0.8347223645059997, 0.9447464501666876, 0.7434996706708905, 0.8449474247014792, 0.0, 0.9874504691392825, 0.9651893735100016, 1.1049896676054538, 0.5719314431531385, 0.21920736720934067, 0.14588954847994234, 1.0, 1.0, 1.0607360753895387, 0.6341463414634146]}
MATERIAL_INPUTS = {'Type0_Op1': 0, 'Type0_Op2': 0, 'Type0_Op3': 0, 'Type0_Op4': 0, 'Type0_Op5': 1, 'Type1_Op1': 0, 'Type1_Op2': 0, 'Type1_Op3': 0, 'Type1_Op4': 0, 'Type1_Op5': 0, 'Type1_Op6': 0, 'Type1_Op7': 2, 'Type2_Op1': 0, 'Type2_Op2': 0, 'Type2_Op3': 0, 'Type2_Op4': 0, 'Type2_Op5': 0, 'Type2_Op6': 0, 'Type2_Op7': 1, 'Type2_Op8': 1, 'Type2_Op9': 1, 'Type3_Op1': 0, 'Type3_Op2': 0, 'Type3_Op3': 0, 'Type3_Op4': 0, 'Type3_Op5': 0, 'Type3_Op6': 0, 'Type3_Op7': 0, 'Type3_Op8': 2, 'Type4_Op1': 0, 'Type4_Op2': 0, 'Type4_Op3': 0, 'Type4_Op4': 0, 'Type4_Op5': 0, 'Type4_Op6': 0, 'Type4_Op7': 0, 'Type4_Op8': 0, 'Type4_Op9': 0, 'Type4_Op10': 2}
DOWNSTREAM_WORK = {'Type2_Op9': 7.0, 'Type2_Op8': 15.0, 'Type4_Op10': 4.0, 'Type3_Op8': 4.0, 'Type2_Op7': 21.0, 'Type1_Op7': 2.5, 'Type0_Op5': 5.0, 'Type4_Op9': 8.666666666666668, 'Type4_Op8': 12.0, 'Type3_Op7': 9.333333333333332, 'Type3_Op6': 6.666666666666666, 'Type2_Op6': 25.666666666666668, 'Type1_Op6': 5.833333333333334, 'Type1_Op5': 6.5, 'Type0_Op4': 10.333333333333332, 'Type4_Op7': 4.0, 'Type4_Op6': 4.0, 'Type4_Op5': 8.666666666666668, 'Type4_Op4': 8.666666666666668, 'Type4_Op3': 12.0, 'Type4_Op2': 12.0, 'Type4_Op1': 12.0, 'Type3_Op5': 4.0, 'Type3_Op4': 9.333333333333332, 'Type3_Op3': 9.333333333333332, 'Type3_Op2': 6.666666666666666, 'Type3_Op1': 6.666666666666666, 'Type2_Op5': 7.0, 'Type2_Op4': 15.0, 'Type2_Op3': 21.0, 'Type2_Op2': 25.666666666666668, 'Type2_Op1': 25.666666666666668, 'Type1_Op4': 5.833333333333334, 'Type1_Op3': 5.833333333333334, 'Type1_Op2': 6.5, 'Type1_Op1': 6.5, 'Type0_Op3': 5.0, 'Type0_Op2': 10.333333333333332, 'Type0_Op1': 10.333333333333332}
RAW_DEPTH = {'Type0_Op1': 1, 'Type0_Op2': 1, 'Type0_Op3': 2, 'Type1_Op1': 1, 'Type1_Op2': 1, 'Type1_Op3': 1, 'Type1_Op4': 1, 'Type2_Op1': 1, 'Type2_Op2': 1, 'Type2_Op3': 2, 'Type2_Op4': 3, 'Type2_Op5': 4, 'Type3_Op1': 1, 'Type3_Op2': 1, 'Type3_Op3': 1, 'Type3_Op4': 1, 'Type3_Op5': 2, 'Type4_Op1': 1, 'Type4_Op2': 1, 'Type4_Op3': 1, 'Type4_Op4': 1, 'Type4_Op5': 1, 'Type4_Op6': 2, 'Type4_Op7': 2}
KIND = '\u5de5\u5e8f\u7c7b\u578b'
COST = '\u5355\u4f4d\u6210\u672c'
ARRIVAL = '\u91c7\u8d2d\u65f6\u95f4'
OP_ID = '\u5de5\u5e8f\u7f16\u53f7'


def predict(tree, vector):
    node = 0
    while tree['left'][node] >= 0:
        node = tree['left'][node] if vector[tree['feature'][node]] <= tree['threshold'][node] else tree['right'][node]
    return tree['value'][node]


def operation(job):
    if 'product_type' in job and 'op_id' in job:
        return 'Type{}_Op{}'.format(job['product_type'], job['op_id'])
    match = re.fullmatch(r'Task_[0-9]+_(Type[0-9]+_Op[0-9]+)', job['job_id'])
    if match is None:
        raise ValueError('Unknown operation identity')
    return match.group(1)


def options(state):
    result = []
    if ROLE == 'procurement':
        types, orders = state['type_list'], state['order_list']
        if len(types) != len(orders):
            raise ValueError('Instance axes differ')
        for product in sorted(set(types)):
            ops = [o for o in state['product_library'][product] if o[KIND] == 0]
            amount = types.count(product)
            for instance in range(amount):
                for k, op in enumerate(ops):
                    cmin, cmax = min(op[COST]), max(op[COST])
                    tmin, tmax = min(op[ARRIVAL]), max(op[ARRIVAL])
                    for choice, (cost, arrival) in enumerate(zip(op[COST], op[ARRIVAL])):
                        vector = [cost, arrival, (cost-cmin)/max(1e-9, cmax-cmin),
                                  (arrival-tmin)/max(1e-9, tmax-tmin), cost-cmin, arrival-tmin,
                                  amount, instance/max(1, amount-1),
                                  RAW_DEPTH.get('Type{}_Op{}'.format(product, op[OP_ID]), 1), len(op[COST])]
                        result.append(({'key': (product, instance, k), 'choice': choice}, vector))
    elif ROLE == 'delivery':
        order, opts = state['order_state'], state['delivery_options']
        fmin, fmax = min(o['freight_cost'] for o in opts), max(o['freight_cost'] for o in opts)
        tmin, tmax = min(o['transport_time'] for o in opts), max(o['transport_time'] for o in opts)
        for o in opts:
            cost = o['freight_cost'] + order['delay_rate'] * max(0., o['transport_time']-order['slack'])
            vector = [o['freight_cost'], o['transport_time'], order['slack'], order['delay_rate'], cost,
                      (o['freight_cost']-fmin)/max(1e-9, fmax-fmin),
                      (o['transport_time']-tmin)/max(1e-9, tmax-tmin)]
            result.append(({'mode_id': o['mode_id']}, vector))
    else:
        for job in state['ready_jobs']:
            windows = job.get('order_windows') or [job.get('deadline_state', {})]
            slack = min(float(w.get('slack', 0.)) for w in windows)
            rate = max(float(w.get('delay_rate', 0.)) for w in windows)
            best = min(v['total_time'] for v in job['machine_metrics'].values())
            for machine, metric in job['machine_metrics'].items():
                if machine not in state['assignable_machines']:
                    continue
                total, setup = metric['total_time'], metric['setup_time']
                late = max(float(w.get('delay_rate', 0.)) * max(0., total-float(w.get('slack', 0.))) for w in windows)
                vector = [metric['processing_time'], setup, total, setup/max(1e-9, total),
                          total/max(1e-9, best), float(setup <= 1e-9), slack, late,
                          MATERIAL_INPUTS.get(operation(job), 0), DOWNSTREAM_WORK.get(operation(job), 0.),
                          float(job.get('downstream_shortage', 0)),
                          len(state['ready_jobs'])/max(1, len(state['assignable_machines'])), rate]
                result.append(({'machine': machine, 'job_id': job['job_id']}, vector))
    return result


def cardinality_context(state):
    durations = [v['total_time'] for j in state['ready_jobs'] for m, v in j['machine_metrics'].items()
                 if m in state['assignable_machines']]
    slacks = [float(w.get('slack', 0.)) for j in state['ready_jobs'] for w in
              (j.get('order_windows') or [j.get('deadline_state', {})])]
    return [len(state['ready_jobs']), len(state['assignable_machines']), min(slacks, default=0.),
            max(durations, default=0.), min(durations, default=0.),
            float(bool(state.get('can_strategically_wait', False))),
            float((state.get('next_event') or {}).get('time_gap', 0.))]


def run(state):
    candidates = options(state)
    if ROLE == 'procurement':
        selected = {}
        for option, vector in candidates:
            rank = (predict(MODEL, vector), -vector[0], -vector[1], -option['choice'])
            key = option['key']
            if key not in selected or rank > selected[key][0]:
                selected[key] = (rank, option['choice'])
        return [[[selected[(p, i, k)][1] for k, op in enumerate(
            [o for o in state['product_library'][p] if o[KIND] == 0])]
            for i in range(state['type_list'].count(p))] for p in sorted(set(state['type_list']))]
    if ROLE == 'delivery':
        option, _ = max(candidates, key=lambda row: (predict(MODEL, row[1]), -row[1][4], -row[0]['mode_id']))
        return option
    if not candidates:
        return []
    machines = sorted(state['assignable_machines'])
    jobs = sorted({o['job_id'] for o, v in candidates})
    graph = nx.Graph()
    left = [('m', m) for m in machines]
    graph.add_nodes_from(left, bipartite=0)
    graph.add_nodes_from([('j', j) for j in jobs], bipartite=1)
    graph.add_edges_from((('m', o['machine']), ('j', o['job_id'])) for o, v in candidates)
    maximum = sum(m in nx.algorithms.bipartite.maximum_matching(graph, top_nodes=left) for m in left)
    count = min(maximum, max(0, int(round(predict(CARD_MODEL, cardinality_context(state))))))
    if count == 0:
        if state.get('can_strategically_wait', False):
            return []
        count = 1
    flow = nx.DiGraph()
    flow.add_node('source', demand=-count)
    flow.add_node('sink', demand=count)
    for m in machines:
        flow.add_edge('source', ('m', m), capacity=1, weight=0)
    for j in jobs:
        flow.add_edge(('j', j), 'sink', capacity=1, weight=0)
    duration_bound = (int(max(v[2] for o, v in candidates)*1000000)+1)*(len(machines)+1)
    tie = (len(candidates)+1)*(len(machines)+1)
    for index, (o, vector) in enumerate(sorted(candidates, key=lambda row: (row[0]['machine'], row[0]['job_id']))):
        cost = -int(round(predict(MODEL, vector)*1000000))*duration_bound + int(round(vector[2]*1000000))
        flow.add_edge(('m', o['machine']), ('j', o['job_id']), capacity=1, weight=cost*tie+index)
    solution = nx.min_cost_flow(flow)
    return [o for o, v in sorted(candidates, key=lambda row: (row[0]['machine'], row[0]['job_id']))
            if solution[('m', o['machine'])].get(('j', o['job_id']), 0) == 1]
