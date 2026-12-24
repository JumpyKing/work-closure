# work-order — 工作单与检查点

## 工作单字段

| 字段 | 含义 |
| --- | --- |
| 来源 | 授权者与依据的用户请求或事件 |
| 原目标 | 用户原话与用户选定的做法（见 `SKILL.md`「目标锁」第 1 条） |
| 级别 | `S`、`M` 或 `L`（L 级须标注子类型 `L-critical` 或 `L-complex`），以及定级理由 |
| 可编辑范围 | 允许写入的白名单目录或文件清单，越界即停 |
| 完成标准 | 可直接核对、可证伪的检查项，任一不符即为未完成；必须含一条交付检查（推到哪个远端/分支、开 MR 还是合并，或已确认的本地文件/补丁范围） |
| 交付范围 | 产物必须落到哪个远端与目标分支、开 MR 还是直接合并、部署是否在本次范围内；用户没写明时按「推分支 + 开 MR」；无共享远端或只交文件/补丁须写明并经用户确认 |
| 不能坏的行为 | 改动前测过基线的现有行为，改动后用同样的检查对比 |
| 预计挂钟 | 预计的活跃挂钟时间与开工时间；累计超过 1.5 倍仍未完成时触发**当轮交付**（报告耗时来源和实际成果，不直接触发 `stopped_root_cause`，见 `references/exceptions.md` 第 6 节） |
| 依赖 | 需要预先存在的可执行文件、profile 与输入 |
| 禁止重复项 | 上游已完成、不得重做的事项 |
| 停止条件 | 触发硬止损（`stopped_root_cause`）或阻塞（`blocked`）的情形 |

## 检查点字段

立项阶段按 `planning.md` 保存规划证据。以 `planning_dir`、`plan_sha256` 记录当前版本目录与 decide 输出。原有 `review` 及其轮次只记录实现后审查。

`task_id`、`workspace`、开工卡（原目标、完成标准、交付范围、不能坏的行为、预计挂钟与开工时间，原样抄自工作单）、级别（含 L 级 `level_subtype`）与理由、计划版本、产物身份（S/M 为 commit SHA，或文件 SHA256 清单路径；L 为逐文件 SHA256 与集合摘要）、交付状态（`mode` 为 `"git_remote"` 或 `"file_or_patch"`、远端/分支/MR 地址或本地交付路径、是否已合并、部署是否在范围内、交付是否完成）、已验证项、缺失证据、审查状态（含 S 级免审标志 `skipped` 与 `skip_reason`）、审查轮次（同一工作单同一验收范围累计，常规最多三轮，用户指定的最后一次复核另记，详见 `references/review.md`）、逐路审查记录（每一路各记一条：`role` 取 `"reviewer_a"` 或 `"reviewer_b"`、`route`、报告路径、报告 SHA256、所审基准、`verdict`、意见处置，经包装器的一路另记 `summary` 路径；各路不得共用一条记录）、下一动作、未知副作用、止损计数（按问题与按操作分别记连续失败，总尝试历史保留）、新增工作记录（每项一句必要性：不做它哪条完成标准或不能坏的行为过不了，证据是什么）、漂移指标 `drift`（开工卡是否先于第一次工具调用；完成标准或做法改过哪些，各附用户原话；每一轮的开工与停下时间及累计活跃分钟数；是否触发过 1.5 倍挂钟超时交付 `soft_timeout_reminded`；请用户决定的次数），收口或停下时填写，未填的项视为未知，用来检验「目标锁」是否起效。

已有项目业务账本不必为逐路审查记录改 schema：主对话可用既有字段表达，或以旁挂证据文件承载该记录，保持检查点单写与项目权威不变。

新建的独立账本（项目没有自己的账本时）用下例的键名，值按任务填写，`status` 取 `SKILL.md`「状态与止损」一节的取值之一。原因：换模型、代理或对话后要按同一结构恢复，各任务各起键名会让恢复靠猜。

```json
{
  "task_id": "wc-20261018-example",
  "workspace": "本次真实任务目录的绝对路径",
  "card": {
    "goal": "用户原话与用户选定的做法",
    "done_when": ["可直接核对的检查（至少一条是交付检查：推到哪个远端/分支、开 MR 还是合并，或已确认的本地文件/补丁范围）"],
    "delivery_scope": "远端与目标分支、MR 还是直接合并、部署是否在本次范围内",
    "must_not_break": ["改动前测过基线的现有行为"],
    "estimate_minutes": 30,
    "started_utc": "2026-10-18T00:00:00Z"
  },
  "level": "S",
  "level_subtype": null,
  "level_reason": "定级理由",
  "status": "executing",
  "plan_version": "v1",
  "start_point": "base commit，或改动前备份目录",
  "artifact_identity": "当前基准：commit SHA，或逐文件 SHA256 清单路径与集合摘要",
  "delivery": {
    "mode": "git_remote",
    "branch": "远端分支名或 null",
    "mr": "MR 地址或 null",
    "local_path": "file_or_patch 模式下的交付路径或 null",
    "merged": false,
    "deployed": false,
    "done": false
  },
  "verified": [],
  "missing_evidence": [],
  "review": {
    "skipped": false,
    "skip_reason": null,
    "rounds_used": 1,
    "records": [
      {
        "round": 1,
        "role": "reviewer_a",
        "route": "native_or_cli_adapter",
        "basis": "所审基准",
        "report": "报告路径",
        "report_sha256": "报告的 SHA256",
        "summary": null,
        "verdict": "APPROVE",
        "disposition": "意见处置"
      }
    ]
  },
  "next_action": "下一动作",
  "unknown_side_effects": [],
  "follow_ups": [],
  "added_work": [],
  "drift": {
    "card_before_first_tool": null,
    "criteria_or_approach_changed": null,
    "rounds": null,
    "minutes_cumulative": null,
    "soft_timeout_reminded": false,
    "user_decisions": null
  },
  "stop_loss": {"by_issue": {}, "by_operation": {}, "history": []},
  "updated_utc": "2026-10-18T00:00:00Z"
}
```

字段补充说明：
- `level_subtype`：S/M 级为 `null`；L 级为 `"L-critical"`（高危敏感改动）或 `"L-complex"`（纯多里程碑功能改动）。
- `summary`：只在经 `scripts/run_cli.py` 包装器的一路填 summary 路径，宿主原生路线为 `null`。
- `review.skipped`：仅在 S 级满足 `references/exceptions.md` 第 1 节轻量免审门禁时为 `true`，并在 `skip_reason` 写明实际改动行数、文件数与全绿自动化命令结果。
- `delivery.done`：常规 Git 交付（`mode = "git_remote"`）只在产物进入共享远端且 PR/MR 已开或已合并后为 `true`；已写入开工卡并经用户确认的无共享远端/本地文件或补丁交付例外（`mode = "file_or_patch"`），在交付文件 SHA256 与通过基准核对一致后可为 `true`（详见 `references/exceptions.md` 第 5 节）。
- 默认交付后记入待办的可选意见写在 `follow_ups`。

止损或超时时，另记 `handoff`（成果路径、版本、证据、未过项、影响、交接时间）和 `final_review_used`，无对应字段用旁挂记录。恢复先查历史，已交接不自动重开，已用过复核不得再派。中断只补缺失的交付步骤。旧记录不明时先核对证据，不能假定尚有复核名额。

检查点是唯一权威状态源：换模型、代理或对话后先读检查点再行动。硬止损只看连续失败与审查轮次：同一问题连续修复加复验失败 3 轮、或同一操作连续 3 次失败即置 `stopped_root_cause` 停止重试、分析根因并交付当前成果；连续计数只能在同一验收项实际通过并附证据后清零，总尝试历史保留；换模型、代理或对话都不能清零。

## 账本位置

项目自带账本时沿用项目既有位置。没有账本时写入 `~/.cursor/work-closure/tasks/` 下以 `task_id` 命名的单独目录中的 `checkpoint.json`，例如 `~/.cursor/work-closure/tasks/wc-20261016-install/checkpoint.json`。该文件只由主对话写入，子代理与被调用模型只读。

## 执行纪律

- `rtk` 是本闭环的依赖，真实位置 `~/.local/bin/rtk`。被委派模型发出的所有 shell 命令以 `rtk` 开头；对 rtk 未专门支持的命令，用 `rtk proxy` 包装执行。目标环境缺少 `rtk` 时置 `blocked`，不静默省略该规则。
- 该 rtk 前缀约束只针对 shell 命令；`scripts/run_cli.py` 用 Python subprocess 参数数组直接调用子进程，不是 shell，argv 数组内不嵌套 `rtk`，也不使用 `shell=True`。
- 辅助 Agent 位于用户级安装路径 `~/.cursor/agents/work-conductor.md`。
- 长任务由主对话通过 PM2 管理，只操作本任务进程，日志必须 `--nostream`。
- 长时间扫描与批量校验应在开始处理每项与完成时输出有界进度；对内容做哈希或逐行检查时使用流式读取，收口时核对结果数量完整，不能把进程退出或局部成功当整项通过。
- 被委派模型不做安装，不改全局配置，不读取凭据；文档、代码与 summary 不写凭据。
- 首次运行或权限变化时先在隔离目录做 Read、Write、Bash canary，由主对话核对真实文件内容。

## 范围验收与快照审计

- S/M 由主对话用 `git status` 与 `git diff --stat` 核对改动只落在工作单白名单内；负载不在 git 中时，与改动前备份逐文件比对。L 级实现前后由主对话对工作单明确的工作目录与保护范围做快照：文件清单、类型、符号链接目标与内容哈希，结合既有版本差异审计；排除项必须在派发前明确写在工作单中。
- 白名单之外发现新增、删除、字节变化或链接目标变化时置 `blocked`：先核实变更归属与影响，不自动删除、回滚或覆盖他人变更。
- 本机制是范围验收：只覆盖工作单声明的目录与保护范围，不声称操作系统沙箱，不覆盖整台电脑；不读取凭据，不做全盘扫描。
- 规划 workspace 使用仅含授权材料的独立目录，真实任务目录记在检查点；恢复仅指依据本闭环检查点继续，不恢复暂停的业务任务、后台自动化或未经授权的外部动作。

## 条件段落：仅限本 Skill 安装维护

以下步骤只在本 Skill 自身安装、更新或修复时执行，普通项目任务不做，也不作为收口条件：

- **包装器四情形**：仅在 `scripts/run_cli.py` 本身有改动时执行 `python3 -I -B scripts/test_run_cli.py`（`-B` 避免在 Skill 目录写入字节码），全部通过才算完成。该测试用假子进程覆盖四类行为（同事件精确匹配通过、model/provider 拆分事件判 `model_mismatch`、模型明确不符立即终止子进程并返回 3 且真实 child 状态放 `child_exit_code`、无任何模型事件且子进程退出 0 时返回 3），以及子进程退出 7 原样透传、信号终止与进程组清理。
- **安装前负对照**：仅首次安装时执行。目标安装位置已存在本 Skill 时停止；负对照提示必须返回 `WORK_CLOSURE_ABSENT`。
- **安装或更新后发现**：三份副本 `~/.cursor/skills/work-closure`、`~/.agents/skills/work-closure`、`~/.claude/skills/work-closure` 逐文件 SHA256 一致，且与审查通过的版本一致；同一提示启动的新进程必须返回 `WORK_CLOSURE_V2_PRESENT`。
