"""事故情景的危险区范围。"""

from math import cos, hypot, radians

from .config import INCIDENT
from .validation import number


def hazard_radius(t: float) -> float:
    """按散场起算的秒数返回危险区半径（m），点燃前半径为零。

    纯函数。负时间或非有限时间应抛出 ValueError。
    """
    number(t, "t")
    elapsed = t - INCIDENT["start_s"]
    if elapsed < 0:
        return 0.0
    return float(min(INCIDENT["max_radius_m"],
                     INCIDENT["initial_radius_m"] + INCIDENT["spread_m_s"] * elapsed))


def _distance(point, line):
    """场馆局部等距近似。取点到整条折线的最短距离，单位 m。"""
    lon, lat = point
    scale = cos(radians(lat))
    xy = [(6371000 * radians(x - lon) * scale, 6371000 * radians(y - lat))
          for x, y in line]
    if len(xy) < 2:
        raise ValueError("边缺少折线坐标")
    closest = float("inf")
    for (x, y), (x2, y2) in zip(xy, xy[1:]):
        dx, dy = x2 - x, y2 - y
        norm = dx * dx + dy * dy
        pos = min(1, max(0, -(x * dx + y * dy) / norm)) if norm else 0
        closest = min(closest, hypot(x + pos * dx, y + pos * dy))
    return closest


def incident_response(graph, t, positions):
    """消费 load_scenario 导出的图和人员经纬度，返回封边集及最近安全边目标。

    S1 的删边已经生效。目标仅为应急重定向指令，不改变人员位置或吸收人数。
    若无安全边可选，保留该人员且目标为 None。
    """
    incident = graph.get("incident")
    radius = hazard_radius(t) if incident else 0.0
    closed, redirects = set(), {}
    if radius:
        center = incident["center_coordinates"]
        safe = {}
        for edge in graph["edges"]:
            key, line = edge["edge_id"], edge["coordinates"]
            if edge.get("closed") or _distance(center, line) <= radius:
                closed.add(key)
            else:
                safe[key] = line
        nearest = {}
        for person, point in positions.items():
            xy = tuple(point)
            if _distance(center, [point, point]) <= radius:
                if xy not in nearest:
                    nearest[xy] = min(safe, key=lambda k: (_distance(point, safe[k]), k),
                                      default=None)
                redirects[person] = nearest[xy]
    return {"radius_m": radius, "closed_edge_ids": closed, "redirects": redirects}
