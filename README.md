# 工控智绘 · PLC 与机器人动画讲解

把一个 PLC、电气控制或机器人工作站知识点，生成为**双击即可离线打开**的单文件 HTML 动画讲解页面：专业释义、通俗比喻、SVG 接线动画、分步时序，以及可编辑的 `STEP_TIMELINE` 驱动代码。内置 39 种常用元件图元和一套统一模板，只需写一份 JSON。

## 演示

三份示例都是单文件 HTML，下载后双击即可离线播放。动图是页面里的分步动画。GitHub 上直接点开 `.html` 只会显示源码，请用页面右上角的下载按钮保存到本地再打开。

### 三相异步电机星三角降压启动

![星三角降压启动](docs/images/star-delta.gif)

[下载示例](docs/demo/star-delta.html)

### 液压站：泵、溢流阀、换向阀与液压缸

![液压站](docs/images/hydraulic-station.gif)

[下载示例](docs/demo/hydraulic-station.html)

### 三相电机正反转 · 双重互锁

![三相电机正反转](docs/images/motor-forward-reverse.gif)

[下载示例](docs/demo/motor-forward-reverse.html)

## 能覆盖的知识点

- 继电器-接触器控制：启停、自锁、互锁、正反转、星三角、顺序控制
- PLC 控制：DI/DO（引脚编号可配置）、定时/计数、传感器、电磁阀、气缸、触摸屏
- 驱动与运动：三相电机、变频器、伺服驱动器、编码器
- 气动：单/双电控阀、气缸、气爪
- 液压：液压泵、溢流阀、换向阀、液压缸、压力表
- 安全：急停、安全继电器、光幕
- 过程与信号：温度/压力/流量、4–20 mA 模拟量、加热器
- 总线与网络：远程 I/O、交换机、总线（PROFINET / Modbus 等用 `fieldbus` 线表示）
- 运动曲线：加速/匀速/减速三段示意
- 机器人工作站：机械臂、输送线、上下料、握手信号

图元用于教学示意，不是标准图集；真实总线报文、PID 整定曲线、复杂液压回路还不在覆盖范围内。

## 目录

```
.
├── SKILL.md                      # 使用说明（适用场景、数据规范、验收标准）
├── assets/
│   ├── lesson_template.html      # 单文件渲染模板（含一份完整样例）
│   └── sample_lesson.json        # 样例数据，可作为写 spec 的起点
├── scripts/
│   ├── build_lesson.py           # spec.json -> 单文件 HTML
│   └── check_lesson.py           # 校验数据与离线可用性
├── docs/
│   ├── demo/                     # 三份可直接打开的示例
│   └── images/                   # README 用的动图与截图
└── evals/evals.json              # 回归测试用的提示词
```

## 安装

本仓库本身就是一个技能目录，`SKILL.md` 在根目录，不需要额外的构建步骤。任选一种方式：

**目录安装（推荐）**

```bash
git clone https://github.com/xingxiaoyiyio/plc-robotics-animation-lesson.git \
  ~/.claude/skills/plc-robotics-animation-lesson
```

也可以下载 ZIP 解压后手动放到技能目录。个人技能放 `~/.claude/skills/`，项目内技能放 `<项目>/.claude/skills/`，确认 `SKILL.md` 位于目录根部。

**打包文件安装**

下载 [plc-robotics-animation-lesson.skill](plc-robotics-animation-lesson.skill)，按客户端的技能导入流程安装。这个文件与目录内容一致，已经包含示例和文档。

**环境要求**

- Python 3.8+（只用标准库，不需要 `pip install`）
- 可选：Chrome，用于本地截图预览

安装后重新加载技能列表，输入类似“帮我做一个三相电机正反转的动画讲解页面”即可触发；不安装也可以直接按下面的命令行方式使用。

## 快速开始

```bash
# 1. 写 spec（可复制 assets/sample_lesson.json 修改）
# 2. 生成
python3 scripts/build_lesson.py my_spec.json output/lesson.html

# 3. 单独校验
python3 scripts/check_lesson.py output/lesson.html
```

`build_lesson.py` 会复制模板、替换 `lesson-data`、补全 `stepIndex` 与 `activeInSteps`、替换页面标题，并在写盘后重新校验。校验不通过时返回非零退出码，适合直接接进自动化流程。

## 校验覆盖

- JSON 可解析、必填字段齐全、元件与导线 id 唯一
- 元件包围盒不越出 1000×580、互不重叠；尺寸按类型自动计算
- 导线两端元件存在、锚点与导线类型合法
- 步骤数 3–6、每步 `activeWires` 与 `states` 引用真实存在
- 专业释义 / 通俗比喻 / 步骤解说字数符合规范
- PLC 引脚默认 X0–X3 / Y0–Y3，可用 `diLabels` / `doLabels` 自定义；每步 `activeInputs` / `activeOutputs` 必须在该 PLC 的标签内
- `plcMapping` 可以列更多 I/O，超出图元标签的只给警告，不报错
- 导线不能从其他元件的包围盒内部穿过，必要时用 `waypoints` 绕开
- 页面无外链、无 CDN、标题占位符已替换

## 图元说明

图元按常见电气符号简化绘制，仅用于教学示意，不替代 GB/T 4728 / IEC 60617 标准图集。“39 种”是本项目自定义的元件清单，不是标准分类。

## 已知边界

- “驱动代码”页只有 `STEP_TIMELINE` 会驱动画布，`COMPONENTS` 与 `WIRING_TOPOLOGY` 为只读参考。
- 一份讲解只讲一个知识点。
- 没有 3D 与真实 PLC 仿真，动画是原理示意。

## License

MIT
