"""Selectable machine-job tradeoff, using only actual local observations."""
import re
import networkx as nx

ROLE = 'sub'
OBJECTIVE = 'reserve'
CARDINALITY = 1
SCALE = 1.0
MATERIAL_INPUTS = {'Type0_Op1': 0, 'Type0_Op2': 0, 'Type0_Op3': 0, 'Type0_Op4': 0, 'Type0_Op5': 1, 'Type1_Op1': 0, 'Type1_Op2': 0, 'Type1_Op3': 0, 'Type1_Op4': 0, 'Type1_Op5': 0, 'Type1_Op6': 0, 'Type1_Op7': 2, 'Type2_Op1': 0, 'Type2_Op2': 0, 'Type2_Op3': 0, 'Type2_Op4': 0, 'Type2_Op5': 0, 'Type2_Op6': 0, 'Type2_Op7': 1, 'Type2_Op8': 1, 'Type2_Op9': 1, 'Type3_Op1': 0, 'Type3_Op2': 0, 'Type3_Op3': 0, 'Type3_Op4': 0, 'Type3_Op5': 0, 'Type3_Op6': 0, 'Type3_Op7': 0, 'Type3_Op8': 2, 'Type4_Op1': 0, 'Type4_Op10': 2, 'Type4_Op2': 0, 'Type4_Op3': 0, 'Type4_Op4': 0, 'Type4_Op5': 0, 'Type4_Op6': 0, 'Type4_Op7': 0, 'Type4_Op8': 0, 'Type4_Op9': 0}
DOWNSTREAM_WORK = {'Type0_Op1': 10.333333333333332, 'Type0_Op2': 10.333333333333332, 'Type0_Op3': 5.0, 'Type0_Op4': 10.333333333333332, 'Type0_Op5': 5.0, 'Type1_Op1': 6.5, 'Type1_Op2': 6.5, 'Type1_Op3': 5.833333333333334, 'Type1_Op4': 5.833333333333334, 'Type1_Op5': 6.5, 'Type1_Op6': 5.833333333333334, 'Type1_Op7': 2.5, 'Type2_Op1': 25.666666666666668, 'Type2_Op2': 25.666666666666668, 'Type2_Op3': 21.0, 'Type2_Op4': 15.0, 'Type2_Op5': 7.0, 'Type2_Op6': 25.666666666666668, 'Type2_Op7': 21.0, 'Type2_Op8': 15.0, 'Type2_Op9': 7.0, 'Type3_Op1': 6.666666666666666, 'Type3_Op2': 6.666666666666666, 'Type3_Op3': 9.333333333333332, 'Type3_Op4': 9.333333333333332, 'Type3_Op5': 4.0, 'Type3_Op6': 6.666666666666666, 'Type3_Op7': 9.333333333333332, 'Type3_Op8': 4.0, 'Type4_Op1': 12.0, 'Type4_Op10': 4.0, 'Type4_Op2': 12.0, 'Type4_Op3': 12.0, 'Type4_Op4': 8.666666666666668, 'Type4_Op5': 8.666666666666668, 'Type4_Op6': 4.0, 'Type4_Op7': 4.0, 'Type4_Op8': 12.0, 'Type4_Op9': 8.666666666666668}

def key(job):
    if 'product_type' in job and 'op_id' in job:
        return 'Type{}_Op{}'.format(job['product_type'], job['op_id'])
    match = re.fullmatch('Task_\\d+_(Type\\d+_Op\\d+)', job['job_id'])
    if match is None:
        raise ValueError('Unknown operation identity')
    return match.group(1)

def maximum(pairs):
    graph = nx.Graph()
    left = sorted({('machine', mi) for (mi, ji, metric) in pairs})
    graph.add_nodes_from(left, bipartite=0)
    graph.add_nodes_from({('job', ji) for (mi, ji, metric) in pairs}, bipartite=1)
    graph.add_edges_from(((('machine', mi), ('job', ji)) for (mi, ji, metric) in pairs))
    return sum((node in nx.algorithms.bipartite.maximum_matching(graph, top_nodes=left) for node in left))

def solve(pairs, machines, jobs, count, objective):
    times = {(mi, ji): int(round(metric['total_time'] * 1000000)) for (mi, ji, metric) in pairs}
    dominant = (max(times.values()) + 1) * (len(machines) + 1)
    tie = (len(jobs) * len(machines) + 1) * (len(machines) + 1)
    flow = nx.DiGraph()
    flow.add_node('source', demand=-count)
    flow.add_node('sink', demand=count)
    for mi in range(len(machines)):
        flow.add_edge('source', ('machine', mi), capacity=1, weight=0)
    for ji in range(len(jobs)):
        flow.add_edge(('job', ji), 'sink', capacity=1, weight=0)
    for (mi, ji, metric) in pairs:
        primary = times[mi, ji]
        if objective == 'critical':
            primary -= int(round(DOWNSTREAM_WORK[key(jobs[ji])] * 1000000)) * dominant
        elif objective == 'material':
            primary -= MATERIAL_INPUTS[key(jobs[ji])] * dominant
        elif objective == 'setup':
            primary += int(round(metric['setup_time'] * 1000000)) * dominant
        elif objective == 'slack':
            windows = jobs[ji].get('order_windows') or [jobs[ji].get('deadline_state', {})]
            urgency = min(((float(w.get('slack', 0.0)) - metric['total_time']) * float(w.get('delay_rate', 0.0)) for w in windows))
            primary += int(round(urgency * 1000000)) * dominant
        flow.add_edge(('machine', mi), ('job', ji), capacity=1, weight=primary * tie + ji * len(machines) + mi)
    selected = nx.min_cost_flow(flow)
    return [{'machine': machines[mi], 'job_id': jobs[ji]['job_id']} for (mi, ji, metric) in pairs if selected['machine', mi].get(('job', ji), 0) == 1]


def run(skill_state):
    machines = sorted(skill_state.get('assignable_machines', []))
    jobs = sorted(skill_state.get('ready_jobs', []), key=lambda j: j['job_id'])
    pairs = [(mi, ji, job['machine_metrics'][machine]) for mi, machine in enumerate(machines)
             for ji, job in enumerate(jobs) if machine in job['machine_metrics']]
    if not pairs:
        return []
    minimum = {ji: min(v['total_time'] for v in job['machine_metrics'].values())
               for ji, job in enumerate(jobs)}
    slacks = {ji: min(float(w.get('slack', 0.)) for w in
              (job.get('order_windows') or [job.get('deadline_state', {})]))
              for ji, job in enumerate(jobs)}
    if OBJECTIVE == 'wait' and skill_state.get('can_strategically_wait', False):
        gap = float((skill_state.get('next_event') or {}).get('time_gap', 0.))
        if 0. <= gap <= SCALE * min(minimum.values()) and all(
                slacks[ji] > minimum[ji] + gap for ji in range(len(jobs))):
            return []
    if OBJECTIVE == 'reserve':
        ji = min(range(len(jobs)), key=lambda i: (slacks[i] - DOWNSTREAM_WORK[key(jobs[i])],
                                                 jobs[i]['job_id']))
        choices = [p for p in pairs if p[1] == ji]
        safe = [p for p in choices if p[2]['total_time'] +
                max(0., DOWNSTREAM_WORK[key(jobs[ji])] - p[2]['processing_time']) <= slacks[ji]]
        if safe and skill_state.get('can_strategically_wait', False):
            chosen = max(safe, key=lambda p: (p[2]['processing_time'], -p[2]['setup_time'], -p[0]))
        else:
            chosen = min(choices, key=lambda p: (p[2]['total_time'], p[0]))
        return [{'machine': machines[chosen[0]], 'job_id': jobs[ji]['job_id']}]
    count = maximum(pairs)
    if CARDINALITY:
        count = min(count, CARDINALITY)
    weights = []
    for mi, ji, metric in pairs:
        value = metric['total_time']
        if OBJECTIVE == 'setup_mix':
            value += SCALE * metric['setup_time']
        elif OBJECTIVE == 'material_mix':
            value -= SCALE * MATERIAL_INPUTS[key(jobs[ji])]
        elif OBJECTIVE == 'chain_mix':
            value -= SCALE * DOWNSTREAM_WORK[key(jobs[ji])]
        elif OBJECTIVE == 'regret':
            value /= max(1e-9, minimum[ji])
            value += SCALE * metric['setup_time'] / max(1e-9, metric['total_time'])
        weights.append(value)
    offset = 1. - min(weights)
    # A common offset preserves the fixed-cardinality matching objective.
    weighted = [(mi, ji, dict(metric, total_time=value + offset))
                for (mi, ji, metric), value in zip(pairs, weights)]
    return solve(weighted, machines, jobs, count, 'duration')
