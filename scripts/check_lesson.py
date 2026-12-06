#!/usr/bin/env python3
"""校验 PLC 动画课件的数据与 HTML。

用法:
    python3 scripts/check_lesson.py output/lesson.html
    python3 scripts/check_lesson.py output/lesson.json
"""

import json
import re
import sys
from pathlib import Path

CANVAS_W, CANVAS_H = 1000, 580

LARGE_TYPES = {"motor", "plc", "cylinder", "robot_arm"}
COMPONENT_TYPES = {
    "power_3phase", "power_24v", "breaker", "button_no", "button_nc", "e_stop",
    "relay", "contactor", "timer", "motor", "lamp", "plc", "sensor",
    "solenoid", "cylinder", "robot_arm", "terminal",
    "vfd", "servo_drive", "encoder", "thermal_relay", "safety_relay",
    "hmi", "conveyor", "analog_sensor", "control_block",
    "hydraulic_pump", "relief_valve", "directional_valve", "hydraulic_cylinder", "hydraulic_tank",
    "pressure_gauge", "temp_sensor", "pressure_transmitter", "flow_meter",
    "heater", "remote_io", "network_switch", "motion_profile",
}
WIRE_TYPES = {
    "l1", "l2", "l3", "power_24v", "power_0v",
    "control", "signal", "interlock", "pneumatic",
    "analog", "fieldbus", "safety", "hydraulic",
}
PINS = {"top", "bottom", "left", "right"}
LAMP_COLORS = {"green", "red", "amber"}
BUTTON_COLORS = {"green", "red", "blue"}

LENGTH_RULES = {
    "subtitle": (45, 90, "专业释义 subtitle"),
    "laymanAnalogy": (60, 110, "通俗比喻 laymanAnalogy"),
}
STEP_SUMMARY_RULE = (30, 60, "laymanSummary")


def component_size(ctype):
    if ctype in LARGE_TYPES:
        return 168, 116
    if ctype == "power_3phase":
        return 148, 82
    if ctype == "lamp":
        return 128, 76
    return 128, 82


def char_len(text):
    """按去掉空白后的字符数计算，标点计入。"""
    return len(re.sub(r"\s", "", text or ""))


def load_lesson(path):
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".html":
        match = re.search(
            r'<script id="lesson-data" type="application/json">(.*?)</script>',
            text, re.S,
        )
        if not match:
            raise ValueError('找不到 <script id="lesson-data" type="application/json"> 数据块')
        raw = match.group(1)
    else:
        raw = text
    return json.loads(raw), text


def _bbox(comp):
    w, h = component_size(comp.get("type"))
    x, y = float(comp.get("x", 0)), float(comp.get("y", 0))
    return x - w / 2, y - h / 2, x + w / 2, y + h / 2


def _overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0 and min(a[3], b[3]) - max(a[1], b[1]) > 0


def _anchor(comp, pin):
    w, h = component_size(comp.get("type"))
    x, y = float(comp.get("x", 0)), float(comp.get("y", 0))
    hw, hh = w / 2, h / 2
    if pin == "top":
        return x, y - hh
    if pin == "bottom":
        return x, y + hh
    if pin == "left":
        return x - hw, y
    if pin == "right":
        return x + hw, y
    return x, y + hh


def _offset(point, pin, distance=14):
    x, y = point
    if pin == "top":
        return x, y - distance
    if pin == "bottom":
        return x, y + distance
    if pin == "left":
        return x - distance, y
    return x + distance, y


def _route_points(wire, components):
    """复刻模板里的 90° 自动布线，用于检查导线是否穿过别的元件。"""
    start = _anchor(components[wire["fromId"]], wire.get("fromPin"))
    end = _anchor(components[wire["toId"]], wire.get("toPin"))
    start_stub = _offset(start, wire.get("fromPin"))
    end_stub = _offset(end, wire.get("toPin"))
    points = [start, start_stub]
    waypoints = wire.get("waypoints") or []
    if waypoints:
        for wp in waypoints:
            prev = points[-1]
            if prev[0] != wp["x"] and prev[1] != wp["y"]:
                points.append((wp["x"], prev[1]))
            points.append((wp["x"], wp["y"]))
        last = points[-1]
        if last[0] != end_stub[0] and last[1] != end_stub[1]:
            points.append((end_stub[0], last[1]))
    elif start_stub[0] != end_stub[0] and start_stub[1] != end_stub[1]:
        if wire.get("fromPin") in ("left", "right"):
            mid_x = round((start_stub[0] + end_stub[0]) / 2)
            points += [(mid_x, start_stub[1]), (mid_x, end_stub[1])]
        else:
            mid_y = round((start_stub[1] + end_stub[1]) / 2)
            points += [(start_stub[0], mid_y), (end_stub[0], mid_y)]
    points += [end_stub, end]
    return points


def _segment_hits_box(p1, p2, box, margin=2):
    left, top, right, bottom = box
    left, top, right, bottom = left + margin, top + margin, right - margin, bottom - margin
    if right <= left or bottom <= top:
        return False
    if p1[1] == p2[1]:
        y = p1[1]
        x1, x2 = sorted((p1[0], p2[0]))
        return top < y < bottom and min(x2, right) - max(x1, left) > margin
    if p1[0] == p2[0]:
        x = p1[0]
        y1, y2 = sorted((p1[1], p2[1]))
        return left < x < right and min(y2, bottom) - max(y1, top) > margin
    return False


def validate(data, html_text=None):
    errors, warnings = [], []

    def err(msg):
        errors.append(msg)

    def warn(msg):
        warnings.append(msg)

    if not isinstance(data, dict):
        return ["lesson-data 必须是一个 JSON 对象"], []

    for key in ("id", "title", "subtitle", "laymanAnalogy", "components", "wires", "steps"):
        if not data.get(key):
            err(f"缺少字段或为空：{key}")
    if errors:
        return errors, warnings

    for key, (low, high, label) in LENGTH_RULES.items():
        n = char_len(data.get(key))
        if not low <= n <= high:
            err(f"{label} 长度 {n} 字，要求 {low}–{high} 字（不计空白，标点计入）")

    if not re.match(r"^[a-z0-9][a-z0-9-]*$", str(data.get("id", ""))):
        warn("id 建议用小写字母、数字和连字符，例如 three-phase-motor")

    # ---- 元件 ----
    comps = data.get("components") or []
    ids = {}
    rects = []
    if len(comps) < 2:
        warn("元件少于 2 个，画布可能过于空")
    for i, comp in enumerate(comps):
        if not isinstance(comp, dict):
            err(f"components[{i}] 不是对象")
            continue
        cid = comp.get("id")
        if not cid:
            err(f"components[{i}] 缺少 id")
            continue
        if cid in ids:
            err(f"元件 id 重复：{cid}")
        ids[cid] = comp
        ctype = comp.get("type")
        if ctype not in COMPONENT_TYPES:
            err(f"元件 {cid} 的 type 不支持：{ctype}")
            continue
        if ctype == "plc":
            for key in ("diLabels", "doLabels"):
                labels = comp.get(key)
                if labels is None:
                    continue
                if not isinstance(labels, list) or len(labels) != 4:
                    err(f"PLC 元件 {cid} 的 {key} 必须是 4 个标签的数组")
                elif len(set(map(str, labels))) != 4:
                    err(f"PLC 元件 {cid} 的 {key} 有重复标签")
        for field in ("code", "name", "laymanRole", "techSpec"):
            if not comp.get(field):
                warn(f"元件 {cid} 缺少 {field}，页面会显示空白")
        if not isinstance(comp.get("x"), (int, float)) or not isinstance(comp.get("y"), (int, float)):
            err(f"元件 {cid} 的 x/y 必须是数字")
            continue
        box = _bbox(comp)
        if box[0] < 0 or box[1] < 0 or box[2] > CANVAS_W or box[3] > CANVAS_H:
            err(f"元件 {cid} 超出 1000×580 画布（包围盒 {tuple(round(v) for v in box)}）")
        if ctype == "lamp":
            color = comp.get("color")
            if color and color not in LAMP_COLORS:
                warn(f"指示灯 {cid} 的 color 只支持 green/red/amber，当前 {color}")
        if ctype in ("button_no", "button_nc", "e_stop"):
            color = comp.get("color")
            if color and color not in BUTTON_COLORS:
                warn(f"按钮 {cid} 的 color 建议用 green/red/blue，当前 {color}")
        rects.append((cid, box))

    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            if _overlap(rects[i][1], rects[j][1]):
                err(f"元件 {rects[i][0]} 与 {rects[j][0]} 的包围盒重叠")

    zones = data.get("zones") or []
    for i, zone in enumerate(zones):
        if not isinstance(zone, dict):
            err(f"zones[{i}] 不是对象")
            continue
        if not all(k in zone for k in ("x", "y", "width", "height")):
            err(f"zones[{i}] 缺少 x/y/width/height")
        elif zone["x"] < 0 or zone["y"] < 0 or zone["x"] + zone["width"] > CANVAS_W or zone["y"] + zone["height"] > CANVAS_H:
            warn(f"区域 {zone.get('id', i)} 超出画布")

    # ---- 导线 ----
    wires = data.get("wires") or []
    wire_ids = {}
    for i, wire in enumerate(wires):
        if not isinstance(wire, dict):
            err(f"wires[{i}] 不是对象")
            continue
        wid = wire.get("id")
        if not wid:
            err(f"wires[{i}] 缺少 id")
            continue
        if wid in wire_ids:
            err(f"导线 id 重复：{wid}")
        wire_ids[wid] = wire
        for end in ("fromId", "toId"):
            target = wire.get(end)
            if target not in ids:
                err(f"导线 {wid} 的 {end} 指向不存在的元件：{target}")
        for pin in ("fromPin", "toPin"):
            if wire.get(pin) not in PINS:
                err(f"导线 {wid} 的 {pin} 必须是 top/bottom/left/right，当前 {wire.get(pin)}")
        if wire.get("wireType") not in WIRE_TYPES:
            err(f"导线 {wid} 的 wireType 不支持：{wire.get('wireType')}")
        if wire.get("waypoints"):
            for k, wp in enumerate(wire["waypoints"]):
                if not isinstance(wp, dict) or "x" not in wp or "y" not in wp:
                    err(f"导线 {wid} 的 waypoints[{k}] 需要 x/y")
        if wire.get("labelAt") and (
            not isinstance(wire["labelAt"], dict)
            or "x" not in wire["labelAt"]
            or "y" not in wire["labelAt"]
        ):
            err(f"导线 {wid} 的 labelAt 需要 x/y")

    # 自动布线穿过了第三个元件：画面上会从元件内部穿过，很难看，也不利于讲解
    for wire in wires:
        if not isinstance(wire, dict):
            continue
        if wire.get("fromId") not in ids or wire.get("toId") not in ids:
            continue
        points = _route_points(wire, ids)
        for other_id, other in ids.items():
            box = _bbox(other)
            if any(_segment_hits_box(p1, p2, box) for p1, p2 in zip(points, points[1:])):
                err(f"导线 {wire.get('id')} 从元件 {other_id} 的包围盒内部穿过，建议加 waypoints 绕开")

    # ---- 步骤 ----
    steps = data.get("steps") or []
    if not 3 <= len(steps) <= 6:
        err(f"steps 需要 3–6 步，当前 {len(steps)} 步")
    plc_io_problem = False
    mentioned = set()
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            err(f"steps[{i}] 不是对象")
            continue
        title = step.get("title") or ""
        summary = step.get("laymanSummary") or ""
        if not title:
            err(f"第 {i + 1} 步缺少 title")
        low, high, label = STEP_SUMMARY_RULE
        n = char_len(summary)
        if not low <= n <= high:
            err(f"第 {i + 1} 步 {label} 长度 {n} 字，要求 {low}–{high} 字")
        duration = step.get("durationMs")
        if not isinstance(duration, (int, float)) or not 800 <= duration <= 20000:
            err(f"第 {i + 1} 步 durationMs 建议在 800–20000 之间，当前 {duration}")
        if not step.get("ladderRung"):
            warn(f"第 {i + 1} 步没有 ladderRung，右侧会少一行逻辑说明")
        active = step.get("activeWires") or []
        if not active:
            warn(f"第 {i + 1} 步没有 activeWires，画布上不会有电流流动")
        for wid in active:
            if wid not in wire_ids:
                err(f"第 {i + 1} 步 activeWires 引用了不存在的导线：{wid}")
        states = step.get("states") or {}
        if not states:
            err(f"第 {i + 1} 步没有 states")
        for cid, state in states.items():
            if cid not in ids:
                err(f"第 {i + 1} 步 states 引用了不存在的元件：{cid}")
                continue
            mentioned.add(cid)
            if not isinstance(state, dict):
                err(f"第 {i + 1} 步 {cid} 的 state 不是对象")
                continue
            if ids[cid].get("type") == "plc":
                di_labels = ids[cid].get("diLabels") or [f"X{k}" for k in range(4)]
                do_labels = ids[cid].get("doLabels") or [f"Y{k}" for k in range(4)]
                for key, allowed in (
                    ("activeInputs", set(map(str, di_labels))),
                    ("activeOutputs", set(map(str, do_labels))),
                ):
                    for point in state.get(key) or []:
                        if point not in allowed:
                            plc_io_problem = True
                            err(f"第 {i + 1} 步 PLC 的 {key} 含 {point}，不在该 PLC 的引脚标签 {sorted(allowed)} 里")
        if step.get("callout"):
            target = step["callout"].get("targetId")
            if target and target not in ids:
                err(f"第 {i + 1} 步 callout.targetId 指向不存在的元件：{target}")
    for cid in ids:
        if cid not in mentioned:
            warn(f"元件 {cid} 从未在任何步骤的 states 中出现，动画不会有变化")

    # ---- activeInSteps 一致性（构建脚本会自动补）----
    for wire in wires:
        if "activeInSteps" not in wire:
            continue
        expected = [i for i, step in enumerate(steps) if wire.get("id") in (step.get("activeWires") or [])]
        if list(wire.get("activeInSteps") or []) != expected:
            warn(f"导线 {wire.get('id')} 的 activeInSteps 与各步 activeWires 不一致（以 activeWires 为准）")

    # ---- PLC 端口表 ----
    known_pins = {f"X{k}" for k in range(4)} | {f"Y{k}" for k in range(4)}
    for comp in ids.values():
        if comp.get("type") != "plc":
            continue
        for key in ("diLabels", "doLabels"):
            for label in comp.get(key) or []:
                known_pins.add(str(label))
    for i, row in enumerate(data.get("plcMapping") or []):
        if not isinstance(row, dict):
            err(f"plcMapping[{i}] 不是对象")
            continue
        io = str(row.get("io", ""))
        for token in re.findall(r"[XY]\d+", io):
            if token not in known_pins:
                plc_io_problem = True
                warn(f"plcMapping[{i}] 的 {token} 不在任何 PLC 元件的引脚标签里；只会出现在表格里，画布不会点亮")
    if plc_io_problem:
        warn("超出范围的 I/O 只会出现在右侧表格里，画布上不会点亮")

    # ---- HTML 检查 ----
    if html_text is not None:
        if "__LESSON_TITLE__" in html_text:
            err("页面标题占位符 __LESSON_TITLE__ 没有被替换")
        if re.search(r'<(?:script|link)[^>]+(?:src|href)\s*=\s*["\'](?:https?:)?//', html_text, re.I):
            err("发现外部脚本或样式引用，离线环境会失效")
        if re.search(r"@import\s+url", html_text, re.I):
            err("发现 @import，离线环境会失效")
        for url in re.findall(r"https?://[^\s\"'<>]+", html_text):
            if not url.startswith("http://www.w3.org/"):
                err(f"发现外部链接：{url}")

    return errors, warnings


def main():
    if len(sys.argv) != 2:
        print("用法: python3 scripts/check_lesson.py <lesson.html|lesson.json>")
        return 2
    try:
        data, text = load_lesson(sys.argv[1])
    except Exception as exc:
        print(f"❌ 读取失败：{exc}")
        return 1
    errors, warnings = validate(data, text if str(sys.argv[1]).lower().endswith(".html") else None)
    for msg in warnings:
        print(f"⚠️  {msg}")
    for msg in errors:
        print(f"❌ {msg}")
    if errors:
        print(f"\n未通过：{len(errors)} 个错误，{len(warnings)} 个警告")
        return 1
    print(f"✅ 通过：0 个错误，{len(warnings)} 个警告")
    return 0


if __name__ == "__main__":
    sys.exit(main())
