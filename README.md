# work-closure

模型无关的 AI 编程任务交付技能，适用于 Claude Code、Cursor、Antigravity、Codex 等多宿主环境。它把明确的交付目标组织成开工卡、独立规划、交叉审查、实施、验收、冻结审查和交付收口，并用检查点支持中断后的恢复。

执行时先锁定目标、做法、交付范围和时间预算，按改动风险选择 S、M、L 三级流程：小改动满足确定性自动化门禁可走轻量免审通道，复杂或高危改动再叠加独立单审或双审。具体模型与 CLI 映射下沉到配置文件，入口 `SKILL.md` 保持精简主干。

## 开始一个任务

适合有明确交付物、需要验收或独立审查的开发任务，以及依据已有检查点继续的未完成任务。普通问答、纯调研和没有验收标准的单一小改动不触发闭环。技能被发现后，仍需用户明确提出交付或恢复任务才会启动。

可以直接给宿主这样的任务说明：

> 使用 work-closure，给 formatDuration 增加负数支持。验收覆盖负数、零和正数，并保持现有正数格式。交付到当前仓库的任务分支并开 PR。

主对话在调用工具前给出开工卡，并写入工作单和检查点。

| 开工卡内容 | 要写清的事项 |
| --- | --- |
| 原目标与做法 | 用户要得到什么，以及已经选定的做法 |
| 完成标准 | 可以直接核对的检查，包括交付检查 |
| 交付范围 | 远端、分支、PR/MR 或合并，以及部署是否在范围内（无远端/补丁交付须写明并确认） |
| 现有行为 | 必须保留的行为，以及改动前的验证基线 |
| 预计时间 | 本轮任务的活跃挂钟预算（超 1.5 倍当轮交付） |
| 级别 | S、M 或 L（L 级注明 `L-critical` 或 `L-complex`），以及定级理由 |

需要读取材料才能确认的内容先写「待核」，读取后补齐。新增工作要解释它解决哪项验收或现有行为问题。变更已锁定的目标、做法或完成标准，需要用户选择。

## 实施前先独立规划

所有新开工任务至少需要两家可核实的模型。给双方同一份需求和基线，互相隔离。两份计划都封存后再交换，分别指出对方遗漏。任一方发现重大分歧时，由第三家先独立分析并封存，再评估匿名方案。主对话展示取舍理由、合并后的步骤与验收方法。缺少必需模型或分歧未解决时暂停实施。

例如迁移账本时，若一方建议停写切换，另一方建议在线双写，先让第三家独立评估允许停机时间、对账不变量和回退条件，再比较两案。用户或产品已确定的边界仍然有效。

[规划检查器](scripts/plan_gate.py) 由宿主分阶段运行，验证记录、顺序和摘要。模型调用、上下文隔离与意见处置由宿主按[操作步骤](references/planning.md)执行。S 级免审只适用于实施后的代码审查。

## 按风险选择流程（角色抽象）

从 L 向 S 判断，命中即采用该级别。提交、推送或正常 CI 发布本身不决定级别，具体外部动作按授权执行。`SKILL.md` 只约定抽象角色（`planner`、`implementer`、`reviewer_a`、`reviewer_b`、`ui_verifier`），具体模型 ID、推理档位与 CLI 适配器统一配置在 [references/routes.json](references/routes.json) 与 [references/routes.md](references/routes.md)。

| 级别 | 改动条件 | 规划与实现 | 独立审查 | 冻结基准 |
| --- | --- | --- | --- | --- |
| L (`L-critical`) | 鉴权、资金、密钥、核心数据、部署或 CI 配置（哪怕一行） | 双案互审；按路由配置选 `implementer` | `reviewer_a` + `reviewer_b` 独立冻结副本双审；改 1 字节即全量重新冻结并双审 | 逐文件 SHA256 与集合摘要 |
| L (`L-complex`) | 多里程碑或高复杂度功能（未触碰高危敏感领域） | 双案互审；按路由配置选 `implementer` | 首轮同 `L-critical` 完整双审；局部/非架构修复后允许基于新基准做两路增量双审 | 逐文件 SHA256 与集合摘要 |
| M | 对外接口、健康检查端点，或跨两个以上相互独立的功能区 | 双案互审；主对话或 1 个子代理实现 | `reviewer_a` + `reviewer_b` 同审 diff，修复后审增量 | commit SHA；文件交付使用 SHA256 清单 |
| S | 未命中 L、M 条件 | 双案互审；主对话或 1 个子代理实现 | 满足确定性轻量免审门禁时主对话自检直接收口；否则 `reviewer_a` 审 diff | commit SHA；文件交付使用 SHA256 清单 |

- **S 级轻量免审门禁**：总变更行数与文件数未超 [references/routes.json](references/routes.json) 的 `s_fast_path` 上限 + 无对外接口/公共配置变更 + 项目对应自动化检查（单测/类型检查/Lint）在最终冻结基准上全绿 + 用户未要求独立审查。全部满足即可跳过外部 `reviewer_a`，省去小改动的审查开销。
- **L 级运维演练例外、定级边界与升级/降级细则**：抽离至 [references/exceptions.md](references/exceptions.md)，按需读取。

## 一次任务怎样完成

1. **立项**。写开工卡、定级、确定可编辑范围，并仅对本次实际要用的外部角色做路由预检。
2. **规划**。执行[双案规划](references/planning.md)，记录合并计划版本和摘要。
3. **实现**。按本级路线实施，只修改工作单允许的文件。
4. **自检**。主对话独立执行与任务对应的验收，保存可复查结果。
5. **冻结**。记录审查与交付使用的 commit SHA 或文件哈希，使审查和交付绑定同一版本。
6. **审查**。S 级满足免审门禁可跳过外部审查；其余按本级路线只读检查，明确给出 `APPROVE` 或 `REVISE`。
7. **按需外部步骤**。执行已授权的 UI 验证、部署或其他外部动作。缺少 UI 能力时记录 `waiting_capability`，独立步骤继续推进。
8. **交付与收口**。核对实际交付版本与通过基准一致，更新检查点并报告结果。

用户未指定交付形式时，默认推送任务分支并开 PR/MR。常规 Git 交付须在共享远端可核对，且 PR/MR 已开或已合并，才可置 `delivery.done = true` 与 `status = verified`；只完成本地验证时保持 `executing`，报告「本地已验证、未交付」。部署（含合并触发的自动发布）须有用户明确授权。

没有共享远端或用户明确要求只交本地文件、补丁时，将该范围写入开工卡 `delivery_scope` 并经用户确认后启用例外：交付前改为核对交付文件/补丁的逐文件 SHA256（L 级含集合摘要）与通过基准一致，核对通过即可置 `delivery.done = true` 与 `status = verified`（细则见 [references/exceptions.md](references/exceptions.md)）。

## 审查、证据与止损

S/M 使用冻结版本的 diff 审查，修复后审增量。L 级首轮使用各自独立的冻结副本双审；修复后，`L-critical` 保持任意 1 字节变化即全量重新冻结并双审，`L-complex` 在局部/非架构性修复后允许基于新基准做两路增量双审。经 CLI 包装器运行的审查须同时满足 `status=ok`、`exit_code=0`、`model_match=true`。证据要求见 [冻结与审查](references/review.md)。

| 触发条件 | 级别 | 处理方式 |
| --- | --- | --- |
| 同一问题连续修复并复验失败 3 轮，或同一操作连续失败 3 次 | 硬止损 | 置 `stopped_root_cause`，停止重试，交付当前成果、根因与验证证据 |
| 同一工作单、同一验收范围审查 3 轮后，仍有未闭合阻断或实质问题 | 硬止损 | 置 `stopped_root_cause`，交付当前版本，标明未过项、原因和影响 |
| 累计活跃工作时间超过预计时间的 1.5 倍仍未完成 | 超时交付 | 当轮交付并说明耗时来源，不等续时 |

默认直接交付当前成果。只有用户明确要求再审时，才对同一范围追加一次限时复核。无论通过、未通过还是超时，都要交付。正式交付受阻时提供可取用的文件或补丁，保留真实审查状态及原有授权和强制门禁。详见[止损时交付当前成果](SKILL.md#止损时交付当前成果)。

时间累计仅计活跃工作时段，扣除停下等待用户或隔夜的空档。审查轮次与连续失败次数分别记录，换模型或会话后继续累计。

## 中断后继续

在新会话中要求按原任务的 `checkpoint.json` 继续即可。主对话先重读原目标、交付范围、完成标准、冻结版本、审查记录和下一动作，再核对实际工作区与远端状态。

项目已有账本时沿用项目位置。独立任务账本默认放在 `~/.cursor/work-closure/tasks/` 下的任务目录，`checkpoint.json` 由主对话单独写入。恢复沿用已有授权，涉及暂停的业务任务、后台自动化或新的外部动作时需核对对应授权。字段说明见 [工作单与检查点](references/work-order.md)。

## 安装与环境配置

选择正在使用的宿主，将仓库克隆到对应技能目录。先准备 Git 和 `rtk`，目标目录应尚不存在。

Claude Code

```bash
rtk git clone https://github.com/JumpyKing/work-closure.git "$HOME/.claude/skills/work-closure"
```

Cursor

```bash
rtk git clone https://github.com/JumpyKing/work-closure.git "$HOME/.cursor/skills/work-closure"
```

Codex / Antigravity（共享 skills 目录）

```bash
rtk git clone https://github.com/JumpyKing/work-closure.git "$HOME/.agents/skills/work-closure"
```

| 依赖 | 使用场景 |
| --- | --- |
| 宿主环境（Claude Code / Cursor / Antigravity / Codex 等） | 执行技能主干与检查点管理 |
| `rtk` | 被委派模型发出的 shell 命令统一加此前缀，未专门支持的命令用 `rtk proxy` |
| Python 3 | CLI 包装器使用标准库，负责调用、证据落盘和模型身份校验 |
| 外部审查/规划 CLI（按 `routes.json` 配置） | 默认配置含 `claude` CLI 与 `cursor-agent`，可按自身订阅替换为其他可用模型 |
| ZCode（可选） | 仅选择 ZCode/GLM 实现路线时需要 |
| PM2 | 管理长任务进程，读取日志时使用 `--nostream` |
| 宿主浏览器工具 | 任务需要 UI 验证时使用 |

使用前按实际机器编辑 [references/routes.json](references/routes.json) 与 [references/work-order.md](references/work-order.md) 中的可执行文件路径、模型 ID、推理档位与账本位置。仓库中的 `~` 路径用于表达主目录；Python subprocess 的参数数组需要实际绝对路径。

## 仓库文件

| 文件 | 内容 |
| --- | --- |
| [SKILL.md](SKILL.md) | 精简主干：目标锁、定级、闭环 8 步、状态与止损、角色触发入口 |
| [references/routes.json](references/routes.json) | 角色到模型、档位、适配器与 S 级免审阈值的唯一配置源 |
| [references/routes.md](references/routes.md) | 路由说明、立项预检、CLI 参数与包装器证据/退出码约定 |
| [references/exceptions.md](references/exceptions.md) | 边缘例外：S 级免审细则、L 级复审拆分、定级边界、运维演练、无远端/补丁 `verified` 统一判定、超时交付 |
| [references/review.md](references/review.md) | 冻结清单、S/M/L 审查门、轮次预算与交付前核对 |
| [references/work-order.md](references/work-order.md) | 工作单、`checkpoint.json` 字段、账本位置与安装维护检查 |
| [scripts/run_cli.py](scripts/run_cli.py) | CLI 调用包装器 |
| [scripts/test_run_cli.py](scripts/test_run_cli.py) | 使用假子进程的包装器回归测试 |

修改包装器时，在仓库根目录运行已有回归测试：

```bash
rtk proxy python3 -I -B scripts/test_run_cli.py
rtk proxy python3 -I -B scripts/test_plan_gate.py
```

## 许可证

[MIT](LICENSE)
