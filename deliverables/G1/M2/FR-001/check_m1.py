"""FR-001 | 两个固定提交的只读核对。Python 3.10+，需要 Git 和 Python 标准库。"""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D
import hashlib
import heapq
from io import BytesIO
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


HERE = Path(__file__).resolve().parent
# 对两版已核验的相对路径与原始字节 SHA-256 映射分别做规范化摘要。
EXPECTED = {
    "FR001": "821f564c3a3f9b2ab2306a7705eb83bb204c7b2bad852d537a810cbade80224e",
    "D026": "91229474530d8033b982363766b7db2bd22b26e0af2ef34cef530aa63933d13a",
}
VERSIONS = {
    "FR001": ("05-M1-531c6e5", "531c6e5cd81a6e0604ce4420c3841233fc40e5ae"),
    "D026": ("02-PR4-D026", "9359f206b101690e3d7e33c99c85f5fc6bb25d9e"),
}
SCRIPTS = {
    "check_g1_data": "9efdcf23efa2a0b97ac57cfa12beca983ebb95cb12e4a62430186cdd7f220933",
    "build_graph": "974181c0d5cb2b4f8d51fb2ba111d0ebbfb59354e936a3aff8c1086c55bfab08",
    "load_scenario": "b68d1f58662f5ce155ab50a0a4ae8d72d3ffdf4736ba80c10e950b8438b14715",
}
GATES = {"G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"}
ZONES = {f"Z{i:02}" for i in range(1, 17)}
MODES = {"metro", "bus", "taxi", "lodging", "walk_home"}
KINDS = {"zone", "gate", "stair", "corridor", "plaza", "road", "sink"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def obj(path):
    return json.loads(path.read_bytes())


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_table(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def extract_revision(commit, name, work):
    """读取本地 Git 对象。先校验整棵文件树，再将已核验的输入释放到临时目录。"""
    root = subprocess.check_output(
        ["git", "-C", str(HERE), "rev-parse", "--show-toplevel"], encoding="utf-8"
    ).strip()
    command = ["git", "-C", root, "archive", "--format=zip", commit]
    result = subprocess.run(command, capture_output=True)
    if result.returncode:
        raise RuntimeError(f"本地缺少 {commit} 或无法导出。请按报告获取两版 Git 对象。")
    with zipfile.ZipFile(BytesIO(result.stdout)) as archive:
        entries = [f for f in archive.infolist() if not f.is_dir()]
        manifest = {f.filename: sha(archive.read(f)) for f in entries}
        packed = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        require(len(manifest) == len(entries) and sha(packed.encode("utf-8")) == EXPECTED[name],
                f"{name} 版本文件或内容与接收清单不符")
        for f in entries:
            dest = (work / f.filename).resolve()
            require(dest.is_relative_to(work), "快照路径越界")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as target:
                target.write(archive.read(f))
    return manifest


def fingerprints(root, expected):
    actual = {}
    for p in root.rglob("*"):
        require(not p.is_symlink(), f"Unexpected link: {p}")
        if p.is_file():
            actual[p.relative_to(root).as_posix()] = sha(p.read_bytes())
    require(expected and expected == actual, f"文件清单不符 {root.name}")
    return actual


def run_m1(work, log, name, *flags):
    args = ["-B", "scripts/" + name + ".py", *flags]
    p = subprocess.run([sys.executable, *args], cwd=work, capture_output=True, timeout=60)
    output = p.stdout.decode("utf-8")
    log.write(f"$ python {' '.join(args)}\nexit={p.returncode}\n[stdout]\n")
    log.write(output + "[stderr]\n" + p.stderr.decode("utf-8"))
    if not output.strip():
        raise RuntimeError(f"{name}: {p.stderr.decode('utf8')}")
    return {"exit": p.returncode, "result": json.loads(output),
            "errors": p.stderr.decode("utf-8").splitlines()}


def package(root, files):
    pack = root / "deliverables/G1/M1/review/D026_UNVERIFIED_验收包.zip"
    if not pack.is_file():
        return None
    result = {}
    with zipfile.ZipFile(pack) as archive:
        require(archive.testzip() is None, "ZIP CRC error")
        readme = archive.read("D026_UNVERIFIED/README.md").decode("utf-8-sig")
        for name in ["nodes.geojson", "edges.geojson", "graph.json", "gate_walktimes.csv", "sinks.csv"]:
            raw = archive.read("D026_UNVERIFIED/draft/" + name)
            digest = sha(raw)
            listed = any(name in line and digest in line for line in readme.splitlines())
            result[name] = {"sha256": digest, "matches_zip_readme": listed,
                            "matches_processed": digest == files["data/processed/" + name]}
    return result


def shortest(adj, start):
    if start not in adj:
        return {}
    queue, dist = [(D(0), start)], {start: D(0)}
    while queue:
        cost, node = heapq.heappop(queue)
        if cost > dist[node]:
            continue
        for e in adj[node]:
            nxt = e["to"]
            d = cost + D(str(e["length"]))
            if d < dist.get(nxt, D("Infinity")):
                dist[nxt] = d
                heapq.heappush(queue, (d, nxt))
    return dist


def nonempty(value):
    if isinstance(value, str):
        return bool(value.strip())
    return bool(value)


def provenance(rows):
    fields = ("assumed_value", "sensitivity_range", "verification_plan", "evidence_ref")
    missing = Counter()
    for row in rows:
        if row["status"] != "UNVERIFIED":
            continue
        for key in fields:
            item = row.get(key)
            if key in fields[:2] and isinstance(item, str) and item:
                item = json.loads(item)
            if not nonempty(item):
                missing[key] += 1
    return {"rows": len(rows), "status": dict(Counter(x["status"] for x in rows)),
            "missing_unverified_metadata": dict(missing)}


def inspect(work, key, manifest, out, evidence):
    loc, commit = VERSIONS[key]
    files = fingerprints(work, manifest)
    for program, expected in SCRIPTS.items():
        require(files["scripts/" + program + ".py"] == expected, "检查脚本版本不匹配")
    d = work / "data/processed"
    config = obj(work / "config/config.yaml")
    config_hash = files["config/config.yaml"]
    graph_file = d / "graph.json"
    graph = obj(graph_file) if graph_file.exists() else None
    details = {"version": commit, "snapshot": loc, "input_files": len(files),
               "config_hash": config_hash, "freeze": config["freeze_status"],
               "config_sha256_file": (work / "config/config.sha256").exists(),
               "graph_sha256": files.get("data/processed/graph.json"),
               "zip_comparison": package(work, files)}
    issues = {}
    def check(name, value):
        if not value:
            issues[name] = False

    with (out / (key + ".log")).open("x", encoding="utf-8", newline="\n") as log:
        log.write(f"{commit}\nPython {sys.version.split()[0]} | {sys.platform}\n")
        data = run_m1(work, log, "check_g1_data")
        build = run_m1(work, log, "build_graph", "--check")
        details["check_g1_data"] = data
        details["build_graph"] = build
        details["load_scenario"] = scenarios = {}
        if graph is not None:
            for ring in (500, 1000):
                for scene in ("S0", "S1", "S2", "S3"):
                    scenarios[f"{ring}-{scene}"] = run_m1(work, log, "load_scenario", scene, "--ring", str(ring))
    stats = build["result"]
    check("data_cli", data["exit"] == 0)
    check("strategy",config["strategy"] == "default")
    check("baseline_parameters",config["dt_s"] == 5 and config["duration_s"] == 7200
          and config["walking_speed_m_s"]["v0"] == 1.34 and config["guidance"]["c0"] == 0.3
          and config["flow_per_m_s"] == dict(corridor=1.3,door=1.2,stair_up=1.0,stair_down=0.9)
          and config["density_people_per_m2"] == dict(max=5.4,risk_threshold=4)
          and config["max_detour_fraction"]==0.2)
    zones = table(d / "zones.csv")
    mapping = table(work / "data/mapping/zones_mapping.csv")
    sinks = table(d / "sinks.csv")
    guide = table(d / "guide_points.csv")
    walks = table(d / "gate_walktimes.csv")
    nodes_raw = obj(d / "nodes.geojson")["features"]
    edges_raw = obj(d / "edges.geojson")["features"]
    nodes = {r["properties"]["node_id"]:r["properties"] for r in nodes_raw}
    edges = {r["properties"]["edge_id"]:r["properties"] for r in edges_raw}
    coords = {r["properties"]["node_id"]:r["geometry"]["coordinates"] for r in nodes_raw}
    details["provenance"] = {n:provenance(rs) for n,rs in {
        "zones":zones, "mapping":mapping, "sinks":sinks, "guide":guide, "walks":walks,
        "nodes":list(nodes.values()), "edges":list(edges.values())}.items()}
    for t,p in details["provenance"].items():
        check("metadata_"+t, not p["missing_unverified_metadata"])
    check("node_ids", len(nodes) == len(nodes_raw) and all(nodes))
    check("edge_ids", len(edges) == len(edges_raw) and all(edges))
    check("geojson", all(r["geometry"]["type"]=="Point" and
          len(r["geometry"]["coordinates"]) == 2 and
          all(math.isfinite(x) and abs(x)<=b for x,b in zip(r["geometry"]["coordinates"],(180,90)))
          and r["properties"]["level"] for r in nodes_raw))
    check("zone_keys",len(zones)==16 and {z["zone_id"] for z in zones}==ZONES)
    mapped=Counter()
    for row in mapping:
        mapped[row["zone_id"]]+=int(row["seats"])
    check("mapping",len({r["raw_id"] for r in mapping})==len(mapping) and set(mapped)==ZONES)
    count=0
    for z in zones:
        zid=z["zone_id"]
        count+=int(z["pop"])
        check(zid+"_population",int(z["pop"])==int(z["seats"])==mapped[zid] and 400<=int(z["pop"])<=900)
        check(zid+"_fields", z["level"] and z["default_gate"] in GATES)
        if graph:
            check(zid+"_node", nodes[zid]["level"]==z["level"] and nodes[zid]["default_gate"]==z["default_gate"])
        evidence["zones"].append(dict(version=key,zone_id=zid,pop=z["pop"],seats=z["seats"],mapped=mapped[zid],
            level=z["level"],default_gate=z["default_gate"],has_zone_node=zid in nodes,status=z["status"]))
    check("total", count==config["audience"]==10000)
    check("D016",mapped["Z02"]==400 and mapped["Z03"]==700)
    by_group = data["result"]["zone_group_populations"]
    check("groups",by_group==dict(vip_boxes=400,floor=1800,tier_1=4200,tier_2=3600))
    check("guide",len(guide)==len({x["point_id"] for x in guide})==20 and
          all(int(x["standing_staff"])==2 and int(x["coverage_radius_m"])==30 for x in guide))

    adj={n:[] for n in nodes}
    segments=defaultdict(list)
    controlled,road,inside,capacity_errors=[],[],set(),[]
    for row in edges_raw:
        e=row["properties"]
        x,y=e["from"],e["to"]
        geom=row["geometry"]
        ident=e["edge_id"]
        check("endpoints_"+ident, x!=y and geom["type"]=="LineString" and geom["coordinates"][0]==coords[x]
              and geom["coordinates"][-1]==coords[y] and e["direction"]=="forward")
        check("dimensions_"+ident,e["width"]>0 and e["length"]>0 and bool(e["segment_id"]) and
              all(math.isfinite(e[k]) for k in ("length","width","slope","capacity")))
        check("slope_"+ident,(e["type"]!="stair_up" or e["slope"]>0) and
              (e["type"]!="stair_down" or e["slope"]<0))
        info=e.get("derivation_inputs",{})
        if "start_level" in info:
            check("direction_"+ident,info["start_level"]==nodes[x]["level"] and info["end_level"]==nodes[y]["level"])
        rate = D(str(config["flow_per_m_s"][e["type"]]))
        expected=D(str(e["width"]))*rate
        if expected != D(str(e["capacity"])):
            capacity_errors.append(ident)
        adj[x].append(e)
        segments[e["segment_id"]].append(e)
        if nodes[x]["type"]==nodes[y]["type"]=="road":
            road.append(e)
        elif info:
            inside.add(e["segment_id"])
        if e.get("width_controlled"):
            controlled.append(e)
            check("controlled_"+ident,e["width"]==5.1 and e["sensitivity_range"]["width_m"]==[1.5,5.1])
        evidence["edges"].append(dict(version=key,edge_id=ident,segment_id=e["segment_id"],source=x,target=y,
            level_from=nodes[x]["level"],level_to=nodes[y]["level"],type=e["type"],length_m=e["length"],width_m=e["width"],
            slope=e["slope"],capacity=e["capacity"],computed_capacity=str(expected),controlled=e.get("width_controlled",False),
            status=e["status"]))
    check("edge_capacity",not capacity_errors)
    for seg,pair in segments.items():
        check("physical_segment_"+seg,len(pair)==1 or (len(pair)==2 and pair[0]["from"]==pair[1]["to"]
              and pair[1]["from"]==pair[0]["to"] and pair[0]["width"]==pair[1]["width"]
              and pair[0]["length"]==pair[1]["length"] and pair[0]["slope"]==-pair[1]["slope"]))
    nodecount=Counter(r["type"] for r in nodes.values())
    gates={n for n,r in nodes.items() if r["type"]=="gate"}
    sink_ids={n for n,r in nodes.items() if r["type"]=="sink"}
    active_zones={e["from"] for e in controlled}&ZONES
    ring500=sum(e.get("ring")==500 for e in road)
    ring1000=sum(e.get("ring") in (500,1000) for e in road)
    degrees=Counter(i for e in edges.values() for i in (e["from"],e["to"]))
    isolated=set(nodes)-set(degrees)
    independent=dict(nodes=len(nodes),edges=len(edges),isolated=len(isolated),outdoor_edges_500m=ring500,
        outdoor_edges_1000m=ring1000,indoor_physical_segments=len(inside),width_controlled_edges=len(controlled),
        zones_without_width_controlled_edge=sorted(ZONES-active_zones),
        node_types={t:nodecount[t] for t in sorted(KINDS)})
    check("graph_stats", all(stats[k]==v for k,v in independent.items()))
    details["network"]={**independent,"edge_types":dict(Counter(e["type"] for e in edges.values())),
        "segments":len(segments),"shared_segments":sum(len(v)==2 for v in segments.values()),
        "controlled_segments":len({e["segment_id"] for e in controlled}),"controlled_zones":len(active_zones),
        "capacity_mismatches":capacity_errors,"gate_ids":sorted(gates)}
    if graph:
        check("D022",len(nodes)>=120 and len(edges)>=330 and not isolated and set(nodecount)==KINDS and
              nodecount["stair"]>=16 and nodecount["corridor"]>=24 and nodecount["plaza"]==4 and
              nodecount["sink"]==5 and gates==GATES and active_zones==ZONES and len(controlled)>=16
              and ring500>=90 and ring1000>=150 and len(inside)>=90 and stats["exits_connected"])
        check("zip",bool(details["zip_comparison"]) and all(
            x["matches_zip_readme"] and x["matches_processed"] for x in details["zip_comparison"].values()))
        check("graph_config",graph["config_sha256"]==config_hash and graph["freeze_status"]==config["freeze_status"]
              and graph["stand_passage_width_variant"]==config["stand_passage_width_m"]["active"]
              and not graph.get("synthetic",False))
        expanded=[dict(**n,coordinates=coords[i],x=coords[i][0],y=coords[i][1],is_exit=i in gates)
                  for i,n in nodes.items()]
        check("graph_nodes",graph["nodes"]==expanded)
        check("graph_edges",graph["edges"]==[dict(**r["properties"],coordinates=r["geometry"]["coordinates"])
                                              for r in edges_raw])
        details["network"]["exit_ids"]=sorted(n["node_id"] for n in graph["nodes"] if n["is_exit"])
        details["network"]["inner_angles"]={k:nodes[k]["derivation_inputs"]["angle_deg"]
                                              for k in sorted(GATES) if k.startswith("G_INNER")}
        check("D030",details["network"]["inner_angles"]==dict(G_INNER_1=-41,G_INNER_2=42))
        check("scenarios",all(s["exit"]==0 for s in scenarios.values()))
        for ring in (500,1000):
            c=scenarios[f"{ring}-S1"]["result"]
            check("S1_"+str(ring), c["incoming_before"]["G_NORTH"]>0 and c["incoming_after"]["G_NORTH"]==0
                  and set(c["removed_edge_ids"])=={k for k,e in edges.items() if "G_NORTH" in (e["from"],e["to"])})
            for scene,center in [("S2","G_NORTH"),("S3","Z03")]:
                incident=scenarios[f"{ring}-{scene}"]["result"]["incident"]
                check(f"{scene}_{ring}",incident["center_node_id"]==center and incident["status"]=="UNVERIFIED")
    details["graph_config_link"] = None if not graph else graph["config_sha256"]==config_hash
    details["graph_matches_geojson"] = None if not graph else not ({"graph_nodes","graph_edges"}&issues.keys())

    # 独立复算每个区到每扇门的有向最短距离，另沿提交的边 ID 序列逐边复核。
    keyset={(r["zone_id"],r["gate_id"]) for r in walks}
    check("matrix_keys",len(walks)==64 and keyset=={(z,g) for z in ZONES for g in GATES})
    paths={src:shortest(adj,src) for src in ZONES|GATES}
    speed=D(str(config["walking_speed_m_s"]["v0"]))
    default={r["zone_id"]:r["default_gate"] for r in zones}
    covered=0
    matrix_counts=Counter()
    route_stairs=0
    for r in walks:
        z,g=r["zone_id"],r["gate_id"]
        status=r["reachable"]
        info=json.loads(r["derivation_inputs"])
        target=paths[z].get(g)
        valid=None
        shortest_time=None
        if status=="true":
            matrix_counts["reachable"]+=1
            route=info["route_edge_ids"]
            cur,total=z,D(0)
            chain=True
            for eid in route:
                e=edges[eid]
                chain &= cur==e["from"]
                cur=e["to"]
                total+=D(str(e["length"]))
            route_stairs+=any(edges[eid]["type"].startswith("stair_") for eid in route)
            shortest_time=(target/speed).quantize(D("0.001"))
            valid=(chain and cur==g and total==target==D(r["distance_m"]) and target>0
                   and D(r["walk_time_s"])==shortest_time>0)
            check(z+"_"+g+"_route",valid)
            valid_source=(info["graph_sha256"]==details["graph_sha256"] and info["config_sha256_prefix"]==config_hash[:12]
                          and D(str(info["speed_m_s"]))==speed and not info["synthetic"]
                          and info["nodes"]==len(nodes) and info["edges"]==len(edges)
                          and r.get("calculation_status")=="DERIVED" and r["status"]==info["path_evidence_status"]=="UNVERIFIED"
                          and bool(r["derivation_formula"]) and bool(r["evidence_ref"]))
            check(z+"_"+g+"_source",valid_source)
            matrix_counts["chain_verified"]+=int(valid)
            matrix_counts["derivation_checked"]+=int(valid_source)
            covered+=int(g==default[z] and valid)
        elif status=="false":
            matrix_counts["unreachable"]+=1
            check(z+"_"+g+"_proof",target is None and z in nodes and g in nodes and r["status"]=="UNREACHABLE"
                  and r["verification_plan"] and r["evidence_ref"] and not r["distance_m"] and not r["walk_time_s"]
                  and info["graph_sha256"]==details["graph_sha256"])
        else:
            matrix_counts["pending"]+=1
            check(z+"_"+g+"_pending",not status and not r["distance_m"] and not r["walk_time_s"]
                  and r["status"]=="UNVERIFIED" and target is None)
        evidence["matrix"].append(dict(version=key,zone_id=z,gate_id=g,default_gate=default[z]==g,reachable=status,
               evidence_status=r["status"],calculation_status=r.get("calculation_status",""),
               distance_m=r["distance_m"],recomputed_m=target,walk_time_s=r["walk_time_s"],
               recomputed_s=shortest_time,path_matches=valid,route_edge_ids=" ".join(info.get("route_edge_ids",[]))
               if isinstance(info.get("route_edge_ids"),list) else ""))
    details["matrix"]={"unique_keys":len(keyset),"default_routes_checked":covered,
        **{name:matrix_counts[name] for name in ("pending","reachable","unreachable","chain_verified","derivation_checked")},
        "paths_with_stairs":route_stairs,
        "empty_fields":{col:sum(not r[col] for r in walks) for col in ("stairs_up","stairs_down","stair_width_m","slope")}}
    if graph:
        check("matrix_full",matrix_counts["chain_verified"]==64 and covered==16)
    check("sinks_keys",len(sinks)==len({s["sink_id"] for s in sinks})==5 and {s["type"] for s in sinks}==MODES)
    details["gate_to_sinks"]={g:sorted(sink_ids.intersection(paths[g])) for g in sorted(gates)}
    rates={}
    for row in sinks:
        k,sid=row["type"],row["sink_id"]
        info=json.loads(row["derivation_inputs"],parse_float=D)
        cap,rate=int(row["capacity"]),D(row["service_rate"])
        if k in ("metro","bus"):
            batch,interval=int(row["batch_size"]),int(row["headway"])
            require(batch>0 and interval>0, "Invalid batch data")
            expected_rate=D(batch)/interval
            expected_cap=info["waiting_batches"]*batch
        elif k=="taxi":
            batch,interval=D(row["batch_size"]),D(row["headway"])
            expected_rate=info["berths"]*batch/interval
            expected_cap=info["waiting_car_batches"]*info["berths"]*batch
            credit=D(0)
            released=0
            for _ in range(120//config["dt_s"]):
                credit+=rate*config["dt_s"]
                released+=int(credit)
                credit-=int(credit)
            details["taxi_arithmetic"]={"berths":info["berths"],"people_per_car":str(batch),
                "seconds_per_car":str(interval),"per_step":str(rate*config["dt_s"]),"people_in_120s":released}
            check("taxi_conversion",released==3 and credit==0 and rate==D("0.025"))
        elif k=="lodging":
            expected_rate=D(info["reception_desks"])/info["time_s_per_person"]
            expected_cap=info["waiting_area_m2"]*info["waiting_density_people_per_m2"]
        else:
            expected_rate=D(info["boundary_width_m"])*D(info["flow_people_per_m_s"])
            expected_cap=expected_rate*info["equivalent_wait_seconds"]
        match=rate>0 and abs(rate-expected_rate)<=D("0.000000005") and cap==expected_cap and cap>=0
        check("sink_"+k,match)
        if graph:
            check("sink_node_"+k,sid in sink_ids and all(abs(float(row[xy])-coords[sid][i])<=1e-8
                                                      for i,xy in enumerate(("x","y"))))
        has_batch_start=any(nonempty(o.get(field)) for o in (info,row)
                            for field in ("first_batch_s","next_batch_s","first_departure_s","timetable","schedule"))
        rates[k]={"capacity":cap,"rate":str(rate),"rate_ok":match,"node_found":sid in sink_ids,
                  "batch_start_field":has_batch_start if k in ("metro","bus") else None}
        evidence["sinks"].append(dict(version=key,mode=k,sink_id=sid,capacity=cap,rate=rate,computed_rate=expected_rate,
                     computed_capacity=expected_cap,matches=match,has_graph_node=sid in sink_ids,
                     first_batch_field=rates[k]["batch_start_field"],status=row["status"]))
    details["sinks"]=rates
    if graph:
        check("outbound",all(set(gids)==sink_ids for gids in details["gate_to_sinks"].values()))
    if key=="FR001":
        check("FR001_scope",graph is None and len(nodes)==69 and len(edges)==158 and
              matrix_counts["pending"]==64 and build["exit"]==1)
    else:
        check("D026_scope",graph is not None and build["exit"]==0)
    details["issues"]=sorted(issues)
    details["inputs_unchanged"]=(files==fingerprints(work,manifest))
    return details


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="保存到新目录。省略时临时复跑并对照归档证据")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        out = args.out.resolve() if args.out else root / "evidence"
        require(not out.exists() or (out.is_dir() and not any(out.iterdir())),
                "为保护原记录，请指定新的空输出目录")
        out.mkdir(parents=True, exist_ok=True)
        rows = {k: [] for k in ("matrix", "zones", "sinks", "edges")}
        summary = {
            "time": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
            "python": sys.version.split()[0],
            "script_sha256": sha(Path(__file__).read_bytes()),
            "input_manifest_sha256": EXPECTED,
            "snapshots": {},
        }
        for key, (_, commit) in VERSIONS.items():
            work = root / key
            files = extract_revision(commit, key, work)
            data = inspect(work, key, files, out, rows)
            require(data["inputs_unchanged"], "检查过程中输入发生变化")
            summary["snapshots"][key] = data
            print(key, commit)
            print("check_g1_data exit =", data["check_g1_data"]["exit"],
                  "| build_graph --check exit =", data["build_graph"]["exit"])
            print("matrix", json.dumps(data["matrix"], ensure_ascii=False))
            print("unexpected differences", data["issues"])
        for name, records in rows.items():
            write_table(out / (name + ".csv"), records)
        versions = summary["snapshots"]
        summary["same_config"] = versions["FR001"]["config_hash"] == versions["D026"]["config_hash"]
        (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf8", newline="\n")
        if any(s["issues"] for s in versions.values()) or not summary["same_config"]:
            return 1
        if args.out is None:
            reference = HERE / "evidence"
            require(versions == obj(reference / "summary.json")["snapshots"], "核验结果与归档不一致")
            for item in out.glob("*.csv"):
                require(table(item) == table(reference / item.name), f"明细不一致 {item.name}")
            print("两版核验结果及四份明细表与归档一致。")
        print("核验完成。FR001 建图退出 1，接收范围限字段与缺测处理联调。")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
