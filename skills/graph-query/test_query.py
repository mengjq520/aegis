import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('query.py')


class QueryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.graph = Path(self.temp.name) / 'graph with spaces.json'
        self.data = {'directed': True, 'multigraph': True, 'nodes': [
            {'id': 'a', 'label': '入口'}, {'id': 'b', 'label': 'Service'},
            {'id': 'c', 'label': 'Repository'}, {'id': 'd', 'label': 'Service'}],
            'links': [{'source': 'a', 'target': 'b', 'relation': 'calls'},
                      {'source': 'a', 'target': 'b', 'relation': 'imports'},
                      {'source': 'b', 'target': 'c', 'relation': 'calls'},
                      {'source': 'c', 'target': 'a', 'relation': 'calls'}]}
        self.write()

    def write(self):
        self.graph.write_text(json.dumps(self.data, ensure_ascii=False), encoding='utf-8')

    def invoke(self, *args, code=0, graph=None):
        result = subprocess.run([sys.executable, str(SCRIPT), *args, '--graph', str(graph or self.graph)], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout if code != 2 else result.stderr)

    def test_search_and_readonly(self):
        before = self.graph.read_bytes()
        result = self.invoke('search', '入口')
        self.assertEqual(result['nodes'][0]['id'], 'a')
        self.assertEqual(before, self.graph.read_bytes())
        self.assertEqual(result['freshness'], 'unknown')

    def test_bfs_dfs_cycle_and_parallel_edges(self):
        for mode in ('bfs', 'dfs'):
            result = self.invoke(mode, 'a', '--direction', 'out')
            self.assertEqual({n['id'] for n in result['nodes']}, {'a', 'b', 'c'})
            self.assertEqual(len(result['edges']), 4)

    def test_direction_and_relation(self):
        result = self.invoke('bfs', 'b', '--direction', 'in', '--relation', 'calls', '--depth', '1')
        self.assertEqual([n['id'] for n in result['nodes']], ['b', 'a'])
        self.assertEqual(len(result['edges']), 1)

    def test_shortest_and_bounds(self):
        self.assertEqual(self.invoke('path', 'a', 'c', '--direction', 'out')['path'], ['a', 'b', 'c'])
        self.assertEqual(self.invoke('path', 'a', 'c', '--direction', 'out', '--depth', '1', code=1)['status'], 'no_match_within_bounds')
        self.assertEqual(len(self.invoke('bfs', 'a', '--limit', '1')['nodes']), 1)
        self.assertTrue(self.invoke('bfs', 'a', '--edge-limit', '1')['edge_limit_reached'])

    def test_gzip(self):
        path = self.graph.with_suffix('.json.gz')
        with gzip.open(path, 'wb') as f:
            f.write(self.graph.read_bytes())
        self.assertEqual(self.invoke('search', 'Repository', graph=path)['nodes'][0]['id'], 'c')

    def test_undirected_and_ambiguous(self):
        self.data['directed'] = False
        self.write()
        self.invoke('bfs', 'a', '--direction', 'out', code=2)
        self.invoke('bfs', 'Service', code=2)

    def test_missing_invalid_and_no_match(self):
        self.invoke('search', 'not-present', code=1)
        self.invoke('search', 'a', graph=self.graph.with_name('missing.json'), code=2)
        self.data['links'][0]['target'] = 'missing'
        self.write()
        self.invoke('search', 'a', code=2)
        self.graph.write_text('{', encoding='utf-8')
        self.invoke('search', 'a', code=2)

    def test_incoming_self_loop(self):
        self.data['links'].append({'source': 'a', 'target': 'a', 'relation': 'calls'})
        self.write()
        result = self.invoke('bfs', 'a', '--direction', 'in', '--depth', '0')
        self.assertEqual(len(result['edges']), 1)
        self.assertEqual(result['edges'][0]['target'], 'a')

    def test_dfs_revisits_shallower_path(self):
        self.data = {'directed': True, 'nodes': [{'id': n, 'label': n} for n in 'abcdef'],
                     'links': [{'source': a, 'target': b, 'relation': 'calls'}
                               for a, b in [('a','b'), ('a','c'), ('c','d'), ('d','e'), ('b','e'), ('e','f')]]}
        self.write()
        result = self.invoke('dfs', 'a', '--direction', 'out', '--depth', '3')
        self.assertEqual({n['id'] for n in result['nodes']}, set('abcdef'))

    def test_invalid_arguments(self):
        result = subprocess.run([sys.executable, str(SCRIPT), 'search', 'a', 'b',
                                 '--graph', str(self.graph)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
