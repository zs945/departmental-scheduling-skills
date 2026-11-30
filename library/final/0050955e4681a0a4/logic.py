"""Selectable matching strategy; does not alter buffer or setup physics."""
import re
import networkx as nx

ROLE = 'final'
OBJECTIVE = 'setup'
CARDINALITY = 0
MATERIAL_INPUTS = {'Type0_Op1': 0, 'Type0_Op2': 0, 'Type0_Op3': 0, 'Type0_Op4': 0, 'Type0_Op5': 1, 'Type1_Op1': 0, 'Type1_Op2': 0, 'Type1_Op3': 0, 'Type1_Op4': 0, 'Type1_Op5': 0, 'Type1_Op6': 0, 'Type1_Op7': 2, 'Type2_Op1': 0, 'Type2_Op2': 0, 'Type2_Op3': 0, 'Type2_Op4': 0, 'Type2_Op5': 0, 'Type2_Op6': 0, 'Type2_Op7': 1, 'Type2_Op8': 1, 'Type2_Op9': 1, 'Type3_Op1': 0, 'Type3_Op2': 0, 'Type3_Op3': 0, 'Type3_Op4': 0, 'Type3_Op5': 0, 'Type3_Op6': 0, 'Type3_Op7': 0, 'Type3_Op8': 2, 'Type4_Op1': 0, 'Type4_Op10': 2, 'Type4_Op2': 0, 'Type4_Op3': 0, 'Type4_Op4': 0, 'Type4_Op5': 0, 'Type4_Op6': 0, 'Type4_Op7': 0, 'Type4_Op8': 0, 'Type4_Op9': 0}
DOWNSTREAM_WORK = {'Type0_Op1': 10.333333333333332, 'Type0_Op2': 10.333333333333332, 'Type0_Op3': 5.0, 'Type0_Op4': 10.333333333333332, 'Type0_Op5': 5.0, 'Type1_Op1': 6.5, 'Type1_Op2': 6.5, 'Type1_Op3': 5.833333333333334, 'Type1_Op4': 5.833333333333334, 'Type1_Op5': 6.5, 'Type1_Op6': 5.833333333333334, 'Type1_Op7': 2.5, 'Type2_Op1': 25.666666666666668, 'Type2_Op2': 25.666666666666668, 'Type2_Op3': 21.0, 'Type2_Op4': 15.0, 'Type2_Op5': 7.0, 'Type2_Op6': 25.666666666666668, 'Type2_Op7': 21.0, 'Type2_Op8': 15.0, 'Type2_Op9': 7.0, 'Type3_Op1': 6.666666666666666, 'Type3_Op2': 6.666666666666666, 'Type3_Op3': 9.333333333333332, 'Type3_Op4': 9.333333333333332, 'Type3_Op5': 4.0, 'Type3_Op6': 6.666666666666666, 'Type3_Op7': 9.333333333333332, 'Type3_Op8': 4.0, 'Type4_Op1': 12.0, 'Type4_Op10': 4.0, 'Type4_Op2': 12.0, 'Type4_Op3': 12.0, 'Type4_Op4': 8.666666666666668, 'Type4_Op5': 8.666666666666668, 'Type4_Op6': 4.0, 'Type4_Op7': 4.0, 'Type4_Op8': 12.0, 'Type4_Op9': 8.666666666666668}


def key(job):
    if 'product_type' in job and 'op_id' in job:
        return "Type{}_Op{}".format(job['product_type'], job['op_id'])
    match = re.fullmatch(r'Task_\d+_(Type\d+_Op\d+)', job['job_id'])
    if match is None:
        raise ValueError('Unknown operation identity')
    return match.group(1)


def maximum(pairs):
    graph = nx.Graph()
    left = sorted({('machine', mi) for mi, ji, metric in pairs})
    graph.add_nodes_from(left, bipartite=0)
    graph.add_nodes_from({('job', ji) for mi, ji, metric in pairs}, bipartite=1)
    graph.add_edges_from((('machine', mi), ('job', ji)) for mi, ji, metric in pairs)
    return sum(node in nx.algorithms.bipartite.maximum_matching(graph, top_nodes=left) for node in left)


def solve(pairs, machines, jobs, count, objective):
    times = {(mi, ji): int(round(metric['total_time'] * 1000000)) for mi, ji, metric in pairs}
    dominant = (max(times.values()) + 1) * (len(machines) + 1)
    tie = (len(jobs) * len(machines) + 1) * (len(machines) + 1)
    flow = nx.DiGraph()
    flow.add_node('source', demand=-count)
    flow.add_node('sink', demand=count)
    for mi in range(len(machines)):
        flow.add_edge('source', ('machine', mi), capacity=1, weight=0)
    for ji in range(len(jobs)):
        flow.add_edge(('job', ji), 'sink', capacity=1, weight=0)
    for mi, ji, metric in pairs:
        primary = times[(mi, ji)]
        if objective == 'critical':
            primary -= int(round(DOWNSTREAM_WORK[key(jobs[ji])] * 1000000)) * dominant
        elif objective == 'material':
            primary -= MATERIAL_INPUTS[key(jobs[ji])] * dominant
        elif objective == 'setup':
            primary += int(round(metric['setup_time'] * 1000000)) * dominant
        elif objective == 'slack':
            windows = jobs[ji].get('order_windows') or [jobs[ji].get('deadline_state', {})]
            urgency = min((float(w.get('slack', 0.)) - metric['total_time']) *
                          float(w.get('delay_rate', 0.)) for w in windows)
            primary += int(round(urgency * 1000000)) * dominant
        flow.add_edge(('machine', mi), ('job', ji), capacity=1,
                      weight=primary * tie + ji * len(machines) + mi)
    selected = nx.min_cost_flow(flow)
    return [{'machine': machines[mi], 'job_id': jobs[ji]['job_id']}
            for mi, ji, metric in pairs if selected[('machine', mi)].get(('job', ji), 0) == 1]


def run(skill_state):
    machines = sorted(skill_state.get('assignable_machines', []))
    jobs = sorted(skill_state.get('ready_jobs', []), key=lambda j: j['job_id'])
    if not machines or not jobs:
        return []
    if OBJECTIVE == 'wait' and skill_state.get('can_strategically_wait', False):
        return []
    pairs = [(mi, ji, job['machine_metrics'][machine]) for mi, machine in enumerate(machines)
             for ji, job in enumerate(jobs) if machine in job['machine_metrics']]
    if not pairs:
        return []
    count = maximum(pairs)
    if CARDINALITY:
        count = min(count, CARDINALITY)
    if OBJECTIVE == 'makespan':
        thresholds = sorted({metric['total_time'] for mi, ji, metric in pairs})
        low, high = 0, len(thresholds) - 1
        while low < high:
            mid = (low + high) // 2
            subset = [p for p in pairs if p[2]['total_time'] <= thresholds[mid]]
            if maximum(subset) >= count:
                high = mid
            else:
                low = mid + 1
        pairs = [p for p in pairs if p[2]['total_time'] <= thresholds[low]]
    if OBJECTIVE == 'family':
        alternatives = []
        for family in sorted({key(j) for j in jobs}):
            subset = [p for p in pairs if key(jobs[p[1]]) == family]
            n = min(count, maximum(subset))
            if n:
                action = solve(subset, machines, jobs, n, 'duration')
                durations = [next(j for j in jobs if j['job_id'] == a['job_id'])
                             ['machine_metrics'][a['machine']]['total_time'] for a in action]
                alternatives.append(((-n, sum(durations), family), action))
        return min(alternatives, key=lambda row: row[0])[1]
    return solve(pairs, machines, jobs, count, OBJECTIVE)
