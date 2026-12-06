#!/usr/bin/env python3
"""把 LessonSpec JSON 合成为单文件 HTML 课件。

用法:
    python3 scripts/build_lesson.py output/spec.json output/lesson.html
"""

import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_lesson import load_lesson, validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "assets" / "lesson_template.html"
DATA_PATTERN = re.compile(
    r'(<script id="lesson-data" type="application/json">)(.*?)(</script>)',
    re.S,
)

DEFAULT_ZONES = [
    {"id": "input", "label": "输入与电源区", "x": 26, "y": 24, "width": 294, "height": 532},
    {"id": "logic", "label": "PLC / 继电器逻辑区", "x": 336, "y": 24, "width": 336, "height": 532},
    {"id": "output", "label": "执行与指示输出区", "x": 688, "y": 24, "width": 286, "height": 532},
]


def prepare(data):
    """补全可推导字段，减少手写错误。"""
    if not data.get("zones"):
        data["zones"] = json.loads(json.dumps(DEFAULT_ZONES))

    steps = data.get("steps") or []
    for index, step in enumerate(steps):
        step["stepIndex"] = index

    wire_steps = {}
    for index, step in enumerate(steps):
        for wire_id in step.get("activeWires") or []:
            wire_steps.setdefault(wire_id, set()).add(index)

    for wire in data.get("wires") or []:
        wire["activeInSteps"] = sorted(wire_steps.get(wire.get("id"), set()))

    return data


def render(data):
    template = TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    output = DATA_PATTERN.sub(
        lambda match: match.group(1) + "\n" + payload + "\n" + match.group(3),
        template,
        count=1,
    )
    title = html.escape(str(data["title"]))
    output = re.sub(
        r"<title>.*?</title>",
        lambda _match: f"<title>{title} · PLC与机器人交互动画课件</title>",
        output,
        count=1,
        flags=re.S,
    )
    output = output.replace("__LESSON_TITLE__", title)
    return output


def main():
    if len(sys.argv) != 3:
        print("用法: python3 scripts/build_lesson.py <spec.json> <lesson.html>")
        return 2

    spec_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        data = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"❌ 读取 spec 失败：{exc}")
        return 1

    data = prepare(data)

    errors, warnings = validate(data)
    if errors:
        print("❌ spec 校验未通过，未生成文件：")
        for msg in errors:
            print(f"   - {msg}")
        return 1

    try:
        output = render(data)
    except Exception as exc:
        print(f"❌ 套用模板失败：{exc}")
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(output, encoding="utf-8")

    # 对生成结果再做一次带 HTML 上下文的检查
    data2, text2 = load_lesson(out_path)
    errors2, warnings2 = validate(data2, text2)
    if errors2:
        print("❌ 输出文件校验未通过：")
        for msg in errors2:
            print(f"   - {msg}")
        return 1

    total_warnings = len(warnings) + len(warnings2)
    print(f"✅ 已生成 {out_path}")
    print(f"   元件 {len(data.get('components', []))} 个 · 导线 {len(data.get('wires', []))} 条 · 步骤 {len(data.get('steps', []))} 步")
    print(f"   校验通过（0 错误，{total_warnings} 警告）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
