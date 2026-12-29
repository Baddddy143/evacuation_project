"""交叉核对事故日志、冻结图出边和草稿未吸收人数。只读。"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]


def check(out):
    raw = (ROOT / "data/processed/graph.json").read_bytes()
    graph = json.loads(raw)
    edges = {e["edge_id"]: e for e in graph["edges"]}
    for group in ("E6", "E10"):
        text = (out / f"{group}_s1.txt").read_text(encoding="utf-8")
        rec = json.loads((out / f"{group}_s1.draft.json").read_bytes())
        if text.splitlines()[0] != rec["run_id"] or sha256(raw).hexdigest() not in text:
            raise ValueError(f"{group} 运行号或图摘要不一致")
        held = 0
        for key, count in re.findall(r"^截止在网 (\w+) (\d+) 人$", text, re.M):
            zone = edges[key]["from"]
            outgoing = [k for k, e in edges.items() if e["from"] == zone]
            times = [int(row.split()[0]) for row in text.splitlines()
                     if "新封" in row and repr(key) in row]
            if outgoing != [key] or len(times) != 1:
                raise ValueError(f"{group} {zone} 须重新核查出边与封边记录")
            held += int(count)
            print(group, zone, "outdegree=1", key, "closed_s", times[0], "held", count)
        served = sum(rec["served_by_mode"].values())
        if held + served != 10000:
            raise ValueError(f"{group} 截止人数无法用受阻边解释")
        print(group, "held", held, "served", served)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "evidence/r2")
    check(parser.parse_args().out)
