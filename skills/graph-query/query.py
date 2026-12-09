#!/usr/bin/env python3
"""Read-only Graphify JSON retrieval; Python standard library only."""
import argparse
from collections import defaultdict, deque
import gzip
import json
from pathlib import Path
import sys


def load_graph(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig') as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError('graph must be an object')
    nodes = data.get('nodes')
    edges = data.get('links', data.get('edges'))
    if not isinstance(nodes, list) or not nodes or not isinstance(edges, list):
        raise ValueError('missing or empty nodes, or invalid links/edges')
    index = {}
    for node in nodes:
        if not isinstance(node, dict) or type(node.get('id')) not in (str, int):
            raise ValueError('invalid node id')
        key = node['id']
        if key in index:
            raise ValueError('duplicate node id')
        index[key] = node
    adj = defaultdict(list)
    directed = data.get('directed') is True
    for edge in edges:
        if not isinstance(edge, dict):
            raise ValueError('invalid edge')
        a, b = edge.get('source'), edge.get('target')
        if type(a) not in (str, int) or type(b) not in (str, int) or a not in index or b not in index:
            raise ValueError('dangling or invalid edge endpoint')
        adj[a].append((b, edge, 'out'))
        adj[b].append((a, edge, 'in'))
    return index, adj, directed


def matches(nodes, term, limit):
    q = term.casefold().strip()
    if not q:
        raise ValueError('empty search term')
    ranked = []
    for key, node in nodes.items():
        label = str(node.get('label', '')).casefold()
        ident = str(key).casefold()
        source = str(node.get('source_file', '')).casefold()
        score = 4 if q in (label, ident) else 3 if q in label or q in ident else 2 if q in source else sum(t in label for t in q.split()) / len(q.split())
        if score:
            ranked.append((score, key))
    ranked.sort(key=lambda item: (-item[0], str(item[1]), type(item[1]).__name__))
    return [key for _, key in ranked[:limit]]


def resolve(nodes, term):
    if term in nodes:
        return term
    exact = [key for key, node in nodes.items() if str(key) == term or str(node.get('label', '')).casefold() == term.casefold()]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        raise ValueError('ambiguous node; use a unique node id')
    raise ValueError('node not found; run search first')


def neighbors(adj, node, direction, relations):
    for target, edge, orientation in adj[node]:
        if direction != 'both' and orientation != direction:
            continue
        if relations and str(edge.get('relation', '')).casefold() not in relations:
            continue
        yield target, edge


def walk(adj, start, direction, relations, depth, limit, dfs=False):
    pending = deque([(start, 0)])
    best_depth = {start: 0}
    emitted = set()
    ordered = []
    while pending:
        node, level = pending.pop() if dfs else pending.popleft()
        if level != best_depth[node]:
            continue
        if node not in emitted:
            emitted.add(node)
            ordered.append(node)
        if level >= depth:
            continue
        for target, _ in neighbors(adj, node, direction, relations):
            if target in best_depth:
                if level + 1 >= best_depth[target]:
                    continue
            elif len(best_depth) >= limit:
                continue
            best_depth[target] = level + 1
            pending.append((target, level + 1))
    return ordered


def shortest(adj, start, end, direction, relations, depth, limit):
    pending = deque([(start, 0)])
    parent = {start: None}
    while pending:
        node, level = pending.popleft()
        if node == end:
            path = []
            while node is not None:
                path.append(node)
                node = parent[node]
            return path[::-1]
        if level < depth:
            for target, _ in neighbors(adj, node, direction, relations):
                if target not in parent and len(parent) < limit:
                    parent[target] = node
                    pending.append((target, level + 1))
    return []


def run(args):
    path = Path(args.graph)
    nodes, adj, directed = load_graph(path)
    if args.direction != 'both' and not directed:
        raise ValueError('direction is not established for this graph')
    relations = {r.casefold() for r in args.relation}
    if args.mode == 'search':
        selected = matches(nodes, args.term, args.limit)
    elif args.mode == 'path':
        if args.target is None:
            raise ValueError('path requires a target node')
        selected = shortest(adj, resolve(nodes, args.term), resolve(nodes, args.target), args.direction, relations, args.depth, args.limit)
    else:
        selected = walk(adj, resolve(nodes, args.term), args.direction, relations, args.depth, args.limit, args.mode == 'dfs')
    chosen = set(selected)
    edges = []
    seen = set()
    truncated = False
    for node in selected:
        for target, edge in neighbors(adj, node, args.direction, relations):
            if target not in chosen or id(edge) in seen:
                continue
            if len(edges) >= args.edge_limit:
                truncated = True
                break
            seen.add(id(edge))
            edges.append(edge)
        if truncated:
            break
    return {'status': 'ok' if selected else 'no_match_within_bounds', 'graph': str(path), 'directed': directed, 'freshness': 'unknown', 'bounded': True, 'edge_limit_reached': truncated, 'nodes': [nodes[k] for k in selected], 'edges': edges, 'path': selected if args.mode == 'path' else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['search', 'bfs', 'dfs', 'path'])
    parser.add_argument('term')
    parser.add_argument('target', nargs='?')
    parser.add_argument('--graph', default='graphify-out/graph.json')
    parser.add_argument('--direction', choices=['both', 'in', 'out'], default='both')
    parser.add_argument('--relation', action='append', default=[])
    parser.add_argument('--depth', type=int, default=3)
    parser.add_argument('--limit', type=int, default=50)
    parser.add_argument('--edge-limit', type=int, default=100)
    args = parser.parse_args()
    if (args.mode == 'path') != (args.target is not None):
        parser.error('only path requires a second node')
    if not 0 <= args.depth <= 20 or not 1 <= args.limit <= 1000 or not 1 <= args.edge_limit <= 5000:
        parser.error('bounds: depth 0..20, limit 1..1000, edge-limit 1..5000')
    try:
        result = run(args)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, ValueError, EOFError, RecursionError) as error:
        print(json.dumps({'status': 'error', 'message': str(error)}, ensure_ascii=True), file=sys.stderr)
        return 2
    return 0 if result['status'] == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main())
