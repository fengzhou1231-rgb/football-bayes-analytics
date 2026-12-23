# 足球竞彩分析 & 胜负任选九研究框架

> [!CAUTION]
> **合规与免责声明**
> 本项目仅提供基于公开足球赛事数据的**概率统计、贝叶斯建模与历史回测研究框架**，所有脚本、规则与分析输出**纯属技术研究与娱乐性数据参考，不构成任何投注建议、收益承诺或实际操作指令**。体育赛事存在高度不确定性与小样本波动，请理性看待模型输出，严禁将本项目用于任何违法违规用途。

一套面向 AI Coding Agent（如 Antigravity / Claude Code / Codex）的开箱即用足球数据分析工作区模板，**适用范围为中国国内体育彩票竞彩足球及传统足彩**，主分析项目涵盖三大核心板块：

1. **竞彩足球 · 胜平负（含让球胜平负）**：贝叶斯泊松 + Elo 实力融合、欧亚盘口三时点对比、2 串 1 组合期望返还率（EV）测算。
2. **竞彩足球 · 总进球数（锁定 2–3 球区间）**：事件分支混合分布建模、强制 `P(0–1 球) | P(2–3 球) | P(4+ 球)` 三列风险披露与尾部风控。
3. **传统足彩 · 胜负任选九（14 选 9）**：穷举 `C(14,9) = 2002` 种选场与双选分配、高置信优先分层、逐场智能权衡「防平（`31/01`）vs 走两头（`30`）」。

---

## 核心特性

- **事件分支贝叶斯泊松模型（`scripts/bayes_poisson_model.py`）**：在基准泊松分布基础上叠加「崩盘分支」（早失球/红牌/乌龙引发的连环失球，`p ≈ 0.12–0.15`），解决传统泊松严重低估大比分尾部概率的问题。
- **伤停与近期状态量化进 λ**：按位置（门将/中卫/后腰/中锋/边锋）对攻防期望进球 `λ` 进行有上限（`±0.35`）的位置折损；近 5–6 场与赛季均值偏离超 `±25%` 时按 40%/60% 加权。
- **总进球 2–3 球三列风险披露**：强制并列输出 `P(0–1 球) | P(2–3 球) | P(4+ 球)`，直接按 `P(2–3 球)` 排序（禁用均值 `μT` 代理），任一侧尾部风险 `> 25%` 禁用绝对化措辞。
- **防虚构与凭证红线（`GEMINI.md`）**：严格禁止未抓取即推算实时比分或比赛状态；所有数值必须可追溯至数据源与时间戳，缺失维度统一标 `UNAVAILABLE`。
- **跨平台纯 HTTP 静默路由（macOS / Windows 10 通用）**：优先使用纯 Python HTTP 与官方公开 API 拉取数据，零浏览器弹窗、零临时文件落盘；严格遵守目标站点访问频率与反爬校验规范。
- **胜负任选九 14 选 9 组合优化（`scripts/rj9_optimizer.py`）**：支持穷举 `C(14,9) = 2002` 种选场与双选分配，对比**纯赔率数学最优**、**零低置信高可靠池**，以及逐场智能权衡**「防平（`31/01`）vs 走两头（`30`）」**。

---

## 目录结构

```text
.
├── .agents/
│   └── skills/
│       └── football-bayes/           # 核心贝叶斯分析技能与市场盘口读法手册
│           ├── SKILL.md
│           └── references/
│               └── odds-market-playbook.md
├── assets/
│   └── wechat-sponsor.jpg            # 微信赞赏码（开源维护自愿支持）
├── docs/
│   └── renxuan9-rules.md             # 胜负任选九场官方玩法规则要点
├── scripts/
│   ├── bayes_poisson_model.py        # 贝叶斯事件分支泊松、伤停λ折损、EV与双选对比引擎
│   └── rj9_optimizer.py              # 胜负任选九 14选9 穷举与智能防平/走两头优化器
├── templates/
│   ├── daily-log-template.md         # 每日赛前分析与赛后复盘日志模板
│   └── ledger-template.md            # 个人模拟积分记录台账模板（空白示例）
├── .gitignore
├── GEMINI.md                         # AI 工作区规则模板（开箱自动生效）
├── LICENSE                           # MIT License
└── README.md
```

---

## 快速上手（macOS / Windows 10 通用）

### 1. 克隆仓库并加载工作区规则

```bash
git clone https://github.com/fengzhou1231-rgb/football-bayes-analytics.git
cd football-bayes-analytics
```

在支持 `GEMINI.md` 与 `.agents/skills/` 规范的 AI Agent（如 Antigravity）中打开本项目目录，工作区规则与核心技能 `football-bayes` 将自动加载生效。

### 2. 验证本地 Python 环境并运行内置 Demo（无需额外依赖）

内置脚本仅使用 Python 3.9+ 标准库即可运行：

```bash
# 运行贝叶斯事件分支泊松与三列风险演示
python3 scripts/bayes_poisson_model.py --demo

# 运行胜负任选九 14选9 优化器演示（纯赔率最优 vs 智能防平/走两头 vs 零低置信）
python3 scripts/rj9_optimizer.py --demo
```

> Windows 10 若使用 `python` 命令，将上方 `python3` 替换为 `python` 即可。

### 3. 可选环境变量配置

- **网络代理**：如需通过代理访问海外数据源，请按标准环境变量方式配置 `HTTP_PROXY` / `HTTPS_PROXY`（示例：`export HTTPS_PROXY=http://127.0.0.1:PORT`）。
- **国际赔率源（可选）**：若需接入独立海外多机构参考赔率，可配置免费 `THE_ODDS_API_KEY`。

### 4. 创建个人模拟记录（可选）

`logs/` 与 `ledger.md` 已在 `.gitignore` 中默认忽略，避免误提交个人记录。如需本地记账与复盘，复制模板文件即可：

```bash
cp templates/ledger-template.md ledger.md
mkdir -p logs
cp templates/daily-log-template.md logs/2026-01-01.md
```

---

## 开源生态与第三方技能致谢

为遵守开源协议与版权规范，本公开仓库**仅内置原创规则、文档模板、Python 建模脚本与核心 `football-bayes` 技能**，未直接打包分发第三方社区技能源码。如需启用更丰富的实时赛单、xG、ClubElo、Dixon-Coles 回测或深度事件流工具链，请通过以下原仓库官方命令按需安装：

| 项目 / 技能 | 原仓库地址 | 开源协议 | 官方安装 / 使用方式 | 核心能力 |
|---|---|---|---|---|
| **`sports-skills`**（含 `football-data` / `sports-news` / `betting` / `markets`） | https://github.com/machina-sports/sports-skills | MIT License | `pip install sports-skills`（需 Python 3.10+） | 免 Key 拉取五大联赛/欧战积分、赛程、xG、ClubElo、英超伤停与去水/EV 数学计算 |
| **`football-prediction-skill`** | https://github.com/JetQiao/football-prediction-skill | 请以原仓库 LICENSE 为准 | `npx -y github:JetQiao/football-prediction-skill doctor` | 分层 Dixon-Coles 概率建模、多时间窗校准、滚动回测与离线 HTML 报告 |
| **`sporttery-advisor-skill`** | https://github.com/coryeleven/sporttery-advisor-skill | 请以原仓库 LICENSE 为准 | `git clone https://github.com/coryeleven/sporttery-advisor-skill.git .agents/skills/sporttery-advisor` | 体彩公开赛单固定奖金解析、让球结构分析与赛后复盘 |
| **`nutmeg`**（+ `football-docs`） | https://github.com/withqwerty/nutmeg | 请以原仓库 LICENSE 为准 | 参见原仓库安装指引 | 足球事件流、xG/PPDA 指标定义与数据源文档核验 |

> 版权声明：上述第三方工具与技能的知识产权均归原作者及对应开源项目所有，使用前请查阅并遵守各自仓库的开源协议。

---

## 支持与赞赏

如果这套开源分析框架与脚本对你的足球数据研究有所帮助，欢迎顺手点一个 **Star ⭐** 支持；如果愿意请作者喝瓶矿泉水，也可以扫描下方微信赞赏码：

<p align="center">
  <img src="./assets/wechat-sponsor.jpg" alt="微信赞赏码" width="240" />
</p>

> **说明**：赞赏纯属对开源代码、规则模板与文档维护的自愿支持，**不附带任何赛事预测、推荐服务或付费答疑**；赞赏留言请勿包含敏感或违规词汇。

---

## 开源协议

本仓库原创代码、文档与配置模板采用 [MIT License](./LICENSE) 开源。
