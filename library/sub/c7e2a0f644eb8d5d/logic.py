"""Preloaded Pareto-derived rules: current department observations only."""
import re
import networkx as nx

ROLE = 'sub'
STYLE = 'storage'
MODEL = {'left': [1, 2, 3, 4, -1, -1, 7, -1, -1, 10, 11, -1, -1, -1, 15, 16, 17, -1, -1, 20, -1, -1, 23, 24, -1, -1, 27, -1, -1], 'right': [14, 9, 6, 5, -1, -1, 8, -1, -1, 13, 12, -1, -1, -1, 22, 19, 18, -1, -1, 21, -1, -1, 26, 25, -1, -1, 28, -1, -1], 'feature': [11, 0, 11, 6, -2, -2, 2, -2, -2, 4, 1, -2, -2, -2, 9, 11, 12, -2, -2, 12, -2, -2, 2, 2, -2, -2, 11, -2, -2], 'threshold': [6.5, 5.666666746139526, 1.25, 86.33999633789062, -2.0, -2.0, 10.238889217376709, -2.0, -2.0, 1.4835002422332764, 6.377777814865112, -2.0, -2.0, -2.0, 23.333333015441895, 10.5, 25.0, -2.0, -2.0, 25.0, -2.0, -2.0, 13.633333206176758, 9.666666507720947, -2.0, -2.0, 12.5, -2.0, -2.0], 'value': [0.5730588457581618, 0.6836998554666649, 0.6025686089576996, 0.7660846497971835, 0.7903517535822079, 0.0, 0.4546328055369735, 0.6283609686195663, 0.1799772578886496, 0.7692087171864521, 0.7818610573289128, 0.6801038606960957, 0.8565820154834737, 0.0, 0.40643957002245834, 0.36892246189860634, 0.4373270218228698, 0.4948621666387423, 0.20740992534515884, 0.2717950390980493, 0.2210483900711363, 0.4405430288492701, 0.6948450221007311, 0.5671671283773216, 0.7823590893569479, 0.3042171682713396, 0.8985549260944151, 0.978986445359987, 0.49755864716236237]}
CARD_MODEL = {'left': [1, 2, 3, -1, -1, 6, -1, -1, 9, 10, -1, -1, 13, -1, -1], 'right': [8, 5, 4, -1, -1, 7, -1, -1, 12, 11, -1, -1, 14, -1, -1], 'feature': [4, 1, 3, -2, -2, 0, -2, -2, 3, 4, -2, -2, 4, -2, -2], 'threshold': [9.849999904632568, 1.5, 10.933333396911621, -2.0, -2.0, 5.0, -2.0, -2.0, 11.46666669845581, 10.572222232818604, -2.0, -2.0, 11.75, -2.0, -2.0], 'value': [0.8220570551452908, 1.0, 0.9932445946435674, 0.9342891278375149, 1.0, 1.0681456133105198, 1.0, 1.5, 0.590987780461556, 0.19188722943929248, 0.3246158559197691, 0.0, 0.76083864378075, 0.9354645990123054, 0.5564382918423988]}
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
