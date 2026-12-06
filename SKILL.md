---
name: plc-robotics-animation-lesson
description: >
  把 PLC 编程、工业电气控制或机器人工作站知识点生成为可离线打开的交互式 HTML 动画讲解页面：专业释义、通俗比喻、SVG 接线动画、分步时序和可编辑的 STEP_TIMELINE 驱动代码。
  当用户要做一个知识点动画、讲解页面或可视化演示，或点名要 PLC 接线、继电器控制、电机启动、气动回路、机器人工作站的交互动画时使用；用户给出知识点并说“生成页面/做成动画”时也使用。
  只问概念、接线方法或故障排查且没要页面时不要用，先用文字回答，末尾再问一句是否需要生成动画讲解页面。
license: MIT
---

# 工控智绘 · PLC 与机器人动画讲解

把知识点做成一份双击就能打开的 HTML 动画讲解页面。模板 `assets/lesson_template.html` 已经写好画布、动效、交互和代码面板，你只需要写一份 `LessonSpec` JSON。不要重写 HTML/CSS/JS，也不要引入任何 CDN——教室和车间经常没有网络，离线可用是这份讲解页面的硬要求。

## 什么时候用

**用**：用户要“一个知识点动画 / 一个讲解页面 / 一个可视化演示”，或者明确说“做成能一步步看的”“发给学员看”。

**不用**：用户只是问“什么是互锁”“星三角怎么接”“气缸不动作怎么排查”。这类问题先用文字回答清楚，末尾问一句“要不要做成动画讲解页面”，不要直接甩一个 HTML。

## 生成流程

命令里的 `scripts/` 指本 Skill 目录下的 `scripts/`。工作目录不在 Skill 目录时，换成绝对路径。

### 1. 写 spec

按下面的 `LessonSpec` 写一个 JSON 文件，建议放在 `output/<slug>.json`。只写数据，不写渲染代码。

### 2. 构建

```bash
python3 scripts/build_lesson.py output/<slug>.json output/<slug>.html
```

脚本会复制模板、替换 `lesson-data`、补全 `stepIndex` 和 `activeInSteps`、替换页面标题，并跑一遍校验。校验不通过会报错退出，按提示改 spec 后重跑。

### 3. 交付

把 `.html` 路径交给用户。需要预览时可以本地截图：

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new \
  --window-size=1680,1050 --screenshot=/tmp/lesson_preview.png \
  "file:///<把这里换成输出的绝对路径>"
```

单独校验已有文件：

```bash
python3 scripts/check_lesson.py output/<slug>.html
```

校验不通过就不要交付——它检查的是坐标越界、元件重叠、导线悬空、字数不达标、步骤引用了不存在的导线或元件、外部依赖这些肉眼容易漏掉的问题。

## LessonSpec

```json
{
  "id": "topic-slug",
  "title": "知识点标题",
  "subtitle": "专业释义（45-90 字）",
  "laymanAnalogy": "通俗比喻（60-110 字）",
  "zones": [
    { "id": "input",  "label": "输入与电源区",     "x": 26,  "y": 24, "width": 294, "height": 532 },
    { "id": "logic",  "label": "PLC / 继电器逻辑区", "x": 336, "y": 24, "width": 336, "height": 532 },
    { "id": "output", "label": "执行与指示输出区",   "x": 688, "y": 24, "width": 286, "height": 532 }
  ],
  "plcMapping": [
    { "io": "X0 (DI)", "device": "SB1 启动按钮", "role": "输入触发信号" },
    { "io": "Y0 (DO)", "device": "YV1 电磁阀",  "role": "驱动执行元件" }
  ],
  "wiringTips": [
    { "title": "接线要点", "detail": "常见接线注意事项或排故口诀" }
  ],
  "components": [
    {
      "id": "DC24V", "type": "power_24v", "code": "DC 24V", "name": "开关电源",
      "laymanRole": "一句话说明它是什么、起什么作用", "techSpec": "DC 24V",
      "x": 173, "y": 96
    }
  ],
  "wires": [
    {
      "id": "w_1", "fromId": "DC24V", "fromPin": "bottom",
      "toId": "SB1", "toPin": "top", "wireType": "power_24v", "label": "+24V"
    }
  ],
  "steps": [
    {
      "stepIndex": 0,
      "title": "第 1 步名称",
      "laymanSummary": "通俗动作解说（30-60 字）",
      "durationMs": 2800,
      "ladderRung": "X0 = 0 -> Y0 = 0",
      "callout": { "targetId": "SB1", "text": "画布底部高亮提示" },
      "activeWires": ["w_1"],
      "states": {
        "DC24V": { "energized": true },
        "SB1": { "pressed": true, "contactsClosed": true }
      }
    }
  ]
}
```

`stepIndex` 和 `activeInSteps` 不用手写：构建脚本会按顺序补上，`activeInSteps` 由每一步的 `activeWires` 反推。

`steps` 写 3–6 步，按“上电待机 → 触发信号 → 逻辑处理 → 执行动作 → 复位”的顺序展开。每一步的 `states` 要覆盖所有会变化的元件，没写到的元件会保持默认关闭状态。

字数按“去掉空白后的字符数”计算，标点计入。`wiringTips` 写 1–3 条，页面会全部列出。`plcTabLabel` 可选，默认 `PLC 接线`；继电器-接触器方案没有 PLC 时写 `接线表` 或 `I/O 与接线`。

### 元件类型

`power_3phase` `power_24v` `breaker` `button_no` `button_nc` `e_stop` `relay` `contactor` `timer` `motor` `lamp` `plc` `sensor` `solenoid` `cylinder` `robot_arm` `terminal`

`vfd` `servo_drive` `encoder` `thermal_relay` `safety_relay` `hmi` `conveyor` `analog_sensor` `control_block`

`hydraulic_pump` `relief_valve` `directional_valve` `hydraulic_cylinder` `hydraulic_tank` `pressure_gauge` `temp_sensor` `pressure_transmitter` `flow_meter` `heater` `remote_io` `network_switch` `motion_profile`

PLC 图元默认画 **X0–X3 / Y0–Y3** 八个引脚。可以在元件上写 `diLabels` / `doLabels`（各 4 个标签），把引脚改成 X10–X13、Y20–Y23 这类编号；一块 PLC 仍只有 4 进 4 出，点位更多时用两块 `plc` 元件分别标号。`plcMapping` 里可以列更多点，但画布只点亮图元上的 4+4 个。

图元按常见电气符号简化绘制，仅用于教学示意，不是 GB/T 4728 / IEC 60617 标准符号库。

### 导线类型与颜色

`l1` `#F59E0B` · `l2` `#10B981` · `l3` `#EF4444` · `power_24v` `#FB7185` · `power_0v` `#38BDF8` · `control` `#FBBF24` · `signal` `#22D3EE` · `interlock` `#A78BFA` · `pneumatic` `#2DD4BF` · `analog` `#C084FC` · `fieldbus` `#F97316` · `safety` `#FACC15` · `hydraulic` `#60A5FA`

锚点 `fromPin` / `toPin` 只能取 `top` `bottom` `left` `right`。需要绕开元件时给导线加 `waypoints: [{x, y}, ...]`，布线引擎会按 90° 折线穿过这些点；不加就自动走中点折线。`flowDirection: "reverse"` 可以让电流脉冲反向流动。标签默认放在路径中点；几张图挤在一起时用 `labelAt: {x, y}` 指定标签位置。

### 状态字段

- 通用 / 继电器 / 接触器 / 电磁阀：`energized` `contactsClosed` `interlockBlocked` `badgeText`
- 按钮 / 断路器：`pressed` `contactsClosed`
- 指示灯：`lit`，配合元件 `color: "green" | "red" | "amber"`
- 电机：`motorMode`（`stopped` / `star` / `delta` / `running`）`rpm` `currentPct`，正反转用 `direction: "forward" | "reverse"`
- 时间继电器：`energized` `timerSeconds` `timerMax`
- PLC：`energized` `activeInputs` `activeOutputs` `badgeText`（改图元底部说明）
- 传感器 / 气缸 / 机械臂：`detected` / `extended` / `armAngle`，传感器可用 `badgeText` 改底部说明
- 变频器：`running` `freqHz` `direction` `fault`
- 伺服驱动器：`enabled` `mode`（`position` / `velocity` / `torque`）`fault`
- 编码器：`running` `pulses` `direction`
- 热继电器：`tripped`
- 安全继电器：`tripped`
- 触摸屏：`screenText` `screenColor`（`green` / `red` / `amber`）
- 输送线：`running` `speed` `direction`
- 模拟量传感器：`value` `unit` `detected`
- 通用控制块：`active` `value` `badgeText`，用于伺服三环、PID、通信架构这类框图
- 液压泵：`running` `pressureBar`
- 溢流阀：`open` `setBar`
- 换向阀：`position`（`left` / `center` / `right`）
- 液压缸：`extended`
- 液压油箱：`levelPct`
- 压力表：`pressureBar`
- 温度传感器：`valueC`
- 压力变送器：`value` `unit`
- 流量计：`value` `unit`
- 加热器：`on` `powerPct` `tempC`
- 远程 I/O：`online`
- 网络交换机：`online`
- 运动曲线：`phase`（`accel` / `cruise` / `decel` / `stop`）`speedPct`
  - `armAngle` 单位是度，绕机械臂根部旋转：负值抬臂、正值压臂，常用 `-40` 到 `20`
  - 机械臂的 `energized: true` 会让末端夹爪变绿，表示正在抓取

## 排版约束（1000 × 580）

元件尺寸由类型决定，位置以中心点 `x, y` 表示：

- 常规元件 **128 × 82**；大型元件 **168 × 116**（`motor`、`plc`、`cylinder`、`robot_arm`）
- `power_3phase` **148 × 82**；`lamp` **128 × 76**
- 左区（输入与电源）`x ≈ 173`，`y` 可取 `95, 225, 375, 485`
- 中区（逻辑与控制）`x ≈ 504`
- 右区（执行与指示）`x ≈ 831`

`check_lesson.py` 会按上面的实际尺寸算包围盒，越界或重叠都会报错，所以不用手算，但排布时按这个网格放。

## 内容准确性

这是教学材料，错了会被学员原样学走。生成时逐条对照：

1. **电压体系一致**：24V 控制回路里不要出现 380V 线圈；星三角只适用于 380V 三相异步电机。
2. **单电控与双电控**：单电控阀失电靠弹簧复位，可以用 `Y0 = 0` 让气缸缩回；双电控阀断电保持位置，必须另有一个复位线圈，不能靠失电复位。
3. **每一步的动作能接上**：前一步断电、后一步却动作，必须在该步 `states` 里写清是谁驱动的。
4. **输入输出成对**：每个输出至少驱一个执行元件，每个输入来自一个真实元件，`plcMapping` 与 `components` 的编号要一致。
5. **互锁要成对**：正反转、星三角的互锁接触器要同时出现，并在步骤状态里体现谁被锁住。
6. **不确定的规格写成定性描述**（如“DC 24V 线圈”“NPN 常开”），不要编具体型号和参数。
7. **机器人工作站要写握手信号**：取料位、放料位、夹紧到位这类反馈输入不能省，否则时序只是示意，节拍会对不上。
8. **星三角要画交叉换相**：主回路必须有 L1→W2、L2→U2、L3→V2 的交叉接线，不能把 U2V2W2 按顺序直连当成三角形。

## 验收

构建脚本通过只代表结构没问题，交付前再自己看三件事：

1. 页面顶部先专业释义、后通俗比喻，顺序不能反。
2. 逐步点一遍：画布上的通电、动作、高亮，和右侧文字说的是同一件事。
3. 模板样例的内容全部换掉了：标题、专业释义、通俗比喻和接线提示里不应残留样例原文（例如“就像门上的弹簧合页”）。示例数据在 `assets/sample_lesson.json`，可以当起点，但交付前要逐字段改掉。

## 已知边界

- “驱动代码”页只有 `STEP_TIMELINE` 会驱动画布；`COMPONENTS` 与 `WIRING_TOPOLOGY` 只读，改了不生效，页面上也已标注。
- 一份讲解只讲一个知识点，不做多页目录。
- `terminal` 画的是端子块，不是触点。
- 没有独立的夹爪图元：用 `cylinder` 表示气爪时，请把 `name` 和 `techSpec` 写清楚，但图元下方的状态文字仍显示“气缸伸出/缩回”。
- 没有热继电器 FR 和独立常开辅助触点图元：用 `relay` / `contactor` 表示，并在 `wiringTips` 或步骤文字里说明用途。
- 电机只有 `stopped` / `star` / `delta` / `running` 四种状态，星三角切换时的灭弧死区只能写进步骤文字，不能单独做一步动画。
- 控制器图元复用 PLC 图元，会显示 DI/DO 引脚；用 `badgeText` 把底部说明改成实际用途。
- 没有 3D、没有真实 PLC 仿真，动画是原理示意。
