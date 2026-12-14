"""Find edges containing every requested related_entities name."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path


def valid_name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("entity names must be nonblank strings")
    return value


class EdgeIndex:
    def __init__(self, graph):
        if not isinstance(graph, dict) or not isinstance(graph.get("edges"), list):
            raise ValueError("expected an object with an edges array")
        self._postings = defaultdict(set)
        for pos, edge in enumerate(graph["edges"]):
            members = edge.get("related_entities") if isinstance(edge, dict) else None
            if not isinstance(members, list):
                raise ValueError(f"edges[{pos}].related_entities must be an array")
            for member in members:
                if not isinstance(member, dict):
                    raise ValueError(f"expected a name object in edges[{pos}]")
                name = valid_name(member.get("name"))
                # 同一超边内的重名只记一次，内容相同的不同超边仍有各自的位置。
                self._postings[name].add(pos)

    def lookup(self, names):
        if not isinstance(names, (list, tuple)) or not names:
            raise ValueError("provide at least one name")
        keys = dict.fromkeys(valid_name(name) for name in names)
        lists = [self._postings.get(key, set()) for key in keys]
        # 从最短倒排表出发，只在同一条超边内验证其余实体。
        lists.sort(key=len)
        seed, *others = lists
        hits = sorted(pos for pos in seed if all(pos in group for group in others))
        return {"names": list(keys), "candidates": len(seed), "positions": hits}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path)
    parser.add_argument("--query", nargs="+", action="append", required=True)
    args = parser.parse_args(argv)
    try:
        index = EdgeIndex(json.loads(args.graph.read_text(encoding="utf-8-sig")))
        results = [index.lookup(names) for names in args.query]
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
