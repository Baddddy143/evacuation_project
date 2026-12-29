"""五秒同步推进。队列按人保留 ID，路段按同一截面的可用通行时间限流。"""

from collections import Counter, defaultdict, deque
from math import floor

from .assignment import people
from .engine import speed_density
from .hazard import incident_response, hazard_radius
from .observations import routing_edges, snapshot
from .queue import sink_absorb
from .router import _Network
from .synthetic import GATES, MODES


class Simulation:
    def __init__(self, data, config, group, seed, assign):
        self.data, self.config = data, config
        self.edges, self.sinks = data["edges"], data["sinks"]
        self.closed = set(data["closed"])
        self.mini = data["status"] == "synthetic"
        self.gates = list(GATES[:3] if self.mini else GATES)
        self.gate_totals = dict.fromkeys(GATES, 0)
        self.mode_totals = dict.fromkeys(MODES, 0)
        self.absorbed = set()
        self.first_gate = {}
        self.segments = defaultdict(list)
        self.on = {}
        self.distance = {}
        self.credit = defaultdict(float)
        self.history = {}
        self.samples, self.windows, self.events = [], [], []
        self.guidance = []
        self.raw, self.completions = {}, []
        self.radius = 0
        self.area = {}
        for k, edge in self.edges.items():
            self.segments[edge["segment_id"]].append(k)
            self.on[k] = deque()
            self.distance[k] = defaultdict(float)
            self.area[k] = edge["width"] * edge["length"]
        self.remaining, self.dest, self.speed, self.fixed = {}, {}, {}, set()
        for pid, (dest, path, assigned, speed) in people(data, group, seed, config, assign).items():
            self.dest[pid], self.speed[pid] = dest, speed
            if assigned:
                self.fixed.add(pid)
            self.enter(pid, path, 0)

    def enter(self, pid, path, t):
        k = path[0]
        if k in self.closed:
            raise ValueError(f"{t}s 不能进入封闭边 {k}")
        self.remaining[pid] = path[1:]
        # 每个速度档共用累计行程。门槛以 m 表示，拥挤时各档均遵守 0.1 m/s 下限。
        due = self.distance[k][self.speed[pid]] + self.edges[k]["length"]
        self.on[k].append((due, pid, t))

    def decisions(self, t, window):
        scenario = self.data["scenario"]
        newly = set()
        if "incident" in scenario and hazard_radius(t) != self.radius:
            # 在每一次半径变化时更新区内指令，已中止的行程不会再累计正常离边样本。
            affected = incident_response(scenario, t, {})
            self.radius = affected["radius_m"]
            newly = affected["closed_edge_ids"] - self.closed
            self.closed.update(newly)
            positions = {}
            for k in self.closed:
                r = self.edges[k]
                start, end = r["coordinates"][0], r["coordinates"][-1]
                for due, pid, _ in self.on[k]:
                    left = max(0.0, due - self.distance[k][self.speed[pid]])
                    f = min(1.0, left / r["length"])
                    positions[pid] = tuple(f * a + (1-f) * b for a, b in zip(start, end))
            if positions:
                targets = incident_response(scenario, t, positions)["redirects"]
                self.guidance.append((t, self.radius, Counter(targets.values())))
        regular = t > 0 and t % 30 == 0
        if not regular and not newly:
            return None
        network, self.history = routing_edges(self.edges, self.closed, self.history, window)
        net = _Network(network, {})

        def shortest(node, dest):
            pair = node, dest
            if pair not in net.cache:
                net.cache[pair] = net.shortest(*pair)
            return net.cache[pair][1]

        # 截断在途样本。只能从该段的安全起点退回，不能跨越封边或跳到异层。
        interrupted = moved = replanned = 0
        for k in sorted(newly):
            source = self.edges[k]["from"]
            queue = self.on[k]
            interrupted += len(queue)
            for _ in range(len(queue)):
                item = queue.popleft()
                pid = item[1]
                alt = shortest(source, self.dest[pid])
                if alt:
                    self.enter(pid, alt, t)
                    moved += 1
                else:
                    queue.append(item)
        changed = eligible = 0
        for k, queue in self.on.items():
            if not queue or k in self.closed:
                continue
            node = self.edges[k]["to"]
            rho = len(queue) / self.area[k]
            forecast = {v: d + 30 * speed_density(v, rho) for v, d in self.distance[k].items()}
            limit = floor(self.credit[k] + self.edges[k]["capacity"] * 30 + 1e-10)
            for rank, (due, pid, _) in enumerate(queue):
                old = self.remaining[pid]
                if not old:
                    continue
                invalid = bool(newly and newly.intersection(old))
                if not regular and not invalid:
                    continue
                eligible += 1
                if pid in self.fixed and not invalid:
                    continue
                dest = self.dest[pid]
                # 夹具的门是区级途经点，到门以后才走向汇点。
                if self.mini and node not in self.gates:
                    via = next((self.edges[x]["to"] for x in old if self.edges[x]["to"] in self.gates), None)
                    new = shortest(node, via) + shortest(via, dest) if via else shortest(node, dest)
                else:
                    new = shortest(node, dest)
                if not new:
                    if invalid:
                        self.remaining[pid] = None
                    continue
                # 以本时刻密度和可放行名额预测下一窗能出边的人员。
                # 每个窗口都重算，预计仍滞留者保留原路径，封边立即处理。
                can_leave = rank < limit and due <= forecast[self.speed[pid]]
                if new != old and (invalid or can_leave):
                    self.remaining[pid] = new
                    changed += 1
                    replanned += int(invalid)
        if newly:
            self.events.append((t, self.radius, sorted(newly), interrupted, moved, replanned))
        return {"eligible": eligible, "changed": changed} if regular else None

    def observe(self, t, reroute):
        occupancy = {k: len(q) for k, q in self.on.items()}
        raw = {k: n / self.area[k] for k, n in occupancy.items()}
        queues = {k: len(s["queue"]) for k, s in self.sinks.items()}
        row = dict(time_s=t, edge_occupancy=occupancy, absorbed=len(self.absorbed),
                   in_network=sum(occupancy.values()), queued=sum(queues.values()), queue_by_sink=queues,
                   peak_density=min(5.4, max(raw.values())),
                   density_clip_count=sum(rho > 5.4 for rho in raw.values()))
        if reroute is not None:
            row["reroute"] = reroute
        if row["absorbed"] + row["in_network"] + row["queued"] != len(self.dest):
            raise ValueError(f"{t}s 人数不守恒")
        self.samples.append(row)
        return raw

    def service(self, dt):
        for k, sink in self.sinks.items():
            result = sink_absorb(sink, [], dt)
            self.sinks[k] = result["next_sink"]
            for pid in result["absorbed_ids"]:
                if pid in self.absorbed or pid not in self.first_gate or self.dest[pid] != k:
                    raise ValueError(f"重复吸收、缺门或去向冲突 {pid}")
                self.absorbed.add(pid)
                self.gate_totals[self.first_gate[pid]] += 1
                self.mode_totals[sink["type"]] += 1

    def advance(self, t, dt, raw):
        self.service(dt)
        end = t + dt
        entering = []
        for keys in self.segments.values():
            busy = [k for k in keys if self.on[k] and k not in self.closed]
            for k in busy:
                r, q = self.edges[k], self.on[k]
                clock = self.distance[k]
                for v0 in clock:
                    clock[v0] += dt * speed_density(v0, raw[k])
                # 对向同时占用则平分截面。只保留不足一人的余量。
                quota = self.credit[k] + r["capacity"] * dt / len(busy)
                slots = floor(quota + 1e-10)
                self.credit[k] = max(0.0, quota - slots)
                for _ in range(min(slots, len(q))):
                    due, pid, start = q[0]
                    rest = self.remaining[pid]
                    if due > clock[self.speed[pid]] or rest is None:
                        break
                    if rest:
                        entering.append((pid, rest))
                    else:
                        sink = self.sinks[self.dest[pid]]
                        if r["to"] != sink["sink_id"]:
                            raise ValueError("路径未到汇点")
                        if len(sink["queue"]) >= sink["capacity"]:
                            break  # 被阻者仍在原边，保留 FIFO 位置与入边时刻
                        sink["queue"].append(pid)
                    q.popleft()
                    if r["to"] in self.gates:
                        self.first_gate.setdefault(pid, r["to"])
                    self.completions.append((k, start, end, 1))
        for pid, path in entering:
            self.enter(pid, path, end)

    def run(self, duration):
        dt = self.config.dt_s
        for t in range(0, duration + 1, dt):
            window = None
            if t and t % 30 == 0:
                window, _ = snapshot(t, self.edges, self.raw, self.completions, dt=dt)
                self.windows.append(window)
                self.raw, self.completions = {}, []
            reroute = self.decisions(t, window)
            raw = self.observe(t, reroute)
            if t != duration:
                self.raw[t] = raw
                self.advance(t, dt, raw)
        edges = {k: {"length": r["length"], "width": r["width"],
                     "occupancy": [s["edge_occupancy"][k] for s in self.samples]}
                 for k, r in self.edges.items()}
        return dict(population=len(self.dest), duration_s=duration, dt_s=dt,
                    absorbed_cumulative=[r["absorbed"] for r in self.samples],
                    c0=self.config.c0, zones=self.data["zones"], gate_ids=self.gates, edges=edges,
                    served_by_gate=self.gate_totals, served_by_mode=self.mode_totals,
                    samples=self.samples, snapshots=self.windows, events=self.events,
                    data=self.data, guidance=self.guidance)
