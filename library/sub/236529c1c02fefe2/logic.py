"""Exploratory local dispatch candidate; selected only by a router."""
import re
import networkx as nx

MATERIAL_INPUTS = {'Type0_Op1': 0, 'Type0_Op2': 0, 'Type0_Op3': 0, 'Type0_Op4': 0, 'Type0_Op5': 1, 'Type1_Op1': 0, 'Type1_Op2': 0, 'Type1_Op3': 0, 'Type1_Op4': 0, 'Type1_Op5': 0, 'Type1_Op6': 0, 'Type1_Op7': 2, 'Type2_Op1': 0, 'Type2_Op2': 0, 'Type2_Op3': 0, 'Type2_Op4': 0, 'Type2_Op5': 0, 'Type2_Op6': 0, 'Type2_Op7': 1, 'Type2_Op8': 1, 'Type2_Op9': 1, 'Type3_Op1': 0, 'Type3_Op2': 0, 'Type3_Op3': 0, 'Type3_Op4': 0, 'Type3_Op5': 0, 'Type3_Op6': 0, 'Type3_Op7': 0, 'Type3_Op8': 2, 'Type4_Op1': 0, 'Type4_Op10': 2, 'Type4_Op2': 0, 'Type4_Op3': 0, 'Type4_Op4': 0, 'Type4_Op5': 0, 'Type4_Op6': 0, 'Type4_Op7': 0, 'Type4_Op8': 0, 'Type4_Op9': 0}
OBJECTIVE = 'lateness'
CARDINALITY = 0


def material_count(job):
    if 'product_type' in job and 'op_id' in job:
        key = "Type{}_Op{}".format(job['product_type'], job['op_id'])
    else:
        match = re.fullmatch(r'Task_\d+_(Type\d+_Op\d+)', job['job_id'])
        key = match.group(1) if match is not None else ''
    return MATERIAL_INPUTS.get(key, 0)


def run(skill_state):
    machines = sorted(skill_state.get('assignable_machines', []))
    jobs = sorted(skill_state.get('ready_jobs', []), key=lambda j: j['job_id'])
    if not machines or not jobs:
        return []
    if OBJECTIVE == 'wait' and skill_state.get('can_strategically_wait', False):
        return []
    pairs = [(mi, ji, job['machine_metrics'][machine])
             for mi, machine in enumerate(machines) for ji, job in enumerate(jobs)
             if machine in job['machine_metrics']]
    if not pairs:
        return []
    bipartite = nx.Graph()
    left = [('machine', i) for i in range(len(machines))]
    bipartite.add_nodes_from(left, bipartite=0)
    bipartite.add_nodes_from([('job', i) for i in range(len(jobs))], bipartite=1)
    bipartite.add_edges_from((('machine', mi), ('job', ji)) for mi, ji, _ in pairs)
    matching = nx.algorithms.bipartite.maximum_matching(bipartite, top_nodes=left)
    maximum = sum(m in matching for m in left)
    count = maximum if CARDINALITY == 0 else min(maximum, CARDINALITY)
    if count == 0:
        return []
    times = { (mi, ji): int(round(metric['total_time'] * 1000000)) for mi, ji, metric in pairs }
    bound = (max(times.values()) + 1) * (len(machines) + 1)
    primary = {}
    for mi, ji, metric in pairs:
        if OBJECTIVE == 'material':
            primary[(mi, ji)] = -material_count(jobs[ji]) * bound + times[(mi, ji)]
        elif OBJECTIVE == 'setup':
            primary[(mi, ji)] = int(round(metric['setup_time'] * 1000000))
        elif OBJECTIVE == 'lateness':
            windows = jobs[ji].get('order_windows') or [jobs[ji].get('deadline_state', {})]
            late = max(float(w.get('delay_rate', 0.)) *
                       max(0., metric['total_time'] - float(w.get('slack', 0.))) for w in windows)
            primary[(mi, ji)] = int(round(late * 1000000))
        else:
            primary[(mi, ji)] = times[(mi, ji)]
    tie_bound = (len(jobs) * len(machines) + 1) * (len(machines) + 1)
    flow = nx.DiGraph()
    flow.add_node('source', demand=-count)
    flow.add_node('sink', demand=count)
    for mi in range(len(machines)):
        flow.add_edge('source', ('machine', mi), capacity=1, weight=0)
    for ji in range(len(jobs)):
        flow.add_edge(('job', ji), 'sink', capacity=1, weight=0)
    for mi, ji, _ in pairs:
        # Integer costs avoid floating-point min-cost-flow convergence issues.
        cost = primary[(mi, ji)] * tie_bound + ji * len(machines) + mi
        flow.add_edge(('machine', mi), ('job', ji), capacity=1, weight=cost)
    solution = nx.min_cost_flow(flow)
    return [{'machine': machines[mi], 'job_id': jobs[ji]['job_id']}
            for mi, ji, _ in pairs if solution[('machine', mi)].get(('job', ji), 0) == 1]
