import io
import itertools
import json
import random
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from hyperedge_lookup import EdgeIndex, main


def build(rows):
    return EdgeIndex({"edges": [
        {"related_entities": [{"name": name} for name in row]} for row in rows
    ]})


def scan(rows, names):
    return [i for i, row in enumerate(rows) if set(names).issubset(row)]


class LookupTests(unittest.TestCase):
    def test_sparse_query(self):
        rows = [
            ["all", str(i), "rare" if i % 100 == 0 else "common",
             "third" if i % 250 == 0 else "other"]
            for i in range(1000)
        ]
        query = ["all", "rare", "third"]
        result = build(rows).lookup(query)
        self.assertEqual(result["candidates"], 4)
        self.assertEqual(result["positions"], scan(rows, query))
        self.assertEqual(result["positions"], [0, 500])

    def test_no_cross_edge_join(self):
        index = build([["a", "b"], ["a", "c"], ["b", "c"]])
        self.assertEqual(index.lookup(["a", "b", "c"])["positions"], [])

    def test_repeated_members_and_equal_edges(self):
        index = build([["王", "王", "周"], [], ["周", "王"], ["周", "王"]])
        result = index.lookup(["王", "周", "王"])
        self.assertEqual(result, {
            "names": ["王", "周"], "candidates": 3, "positions": [0, 2, 3]
        })

    def test_unknown_and_empty_graph(self):
        for rows in ([], [["a"]]):
            result = build(rows).lookup(["a", "A"])
            self.assertEqual(result["positions"], [])
            self.assertEqual(result["candidates"], 0)

    def test_index_reuse_against_scan(self):
        rng = random.Random(42)
        rows = [rng.choices("abcde", k=rng.randrange(7)) for _ in range(80)]
        index = build(rows)
        for size in range(1, 5):
            for names in itertools.combinations("abcdef", size):
                self.assertEqual(index.lookup(names)["positions"], scan(rows, names))

    def test_reject_invalid_graph_or_query(self):
        for graph in ([], {}, {"edges": [{}]}, {"edges": [{"related_entities": ["a"]}]}):
            with self.assertRaises(ValueError):
                EdgeIndex(graph)
        for names in ([], [" "], ["a", None], "abc"):
            with self.assertRaises(ValueError):
                build([]).lookup(names)

    def test_cli_batch(self):
        path = str(Path(__file__).with_name("graph.json"))
        with redirect_stdout(io.StringIO()) as out:
            code = main([path, "--query", "Ada", "Lee", "--query", "Nobody"])
        self.assertEqual(code, 0)
        self.assertEqual([r["positions"] for r in json.loads(out.getvalue())], [[0, 2], []])
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main([path, "--query", " "]), 2)
