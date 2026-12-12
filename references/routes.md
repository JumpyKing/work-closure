# routes — 角色路由与 CLI 包装

具体角色到模型 ID、推理档位与 CLI 入口的映射统一保存在 `references/routes.json`。更换日常主力模型或工具链时，只更新 `references/routes.json`（及本文件中对应的适配器调用说明），无需改动 `SKILL.md` 或 `references/review.md`。

宿主原生执行入口不经包装器：按 `references/routes.json` 与宿主可用配置显式选择对应 `implementer`（或 S/M 级原生 `reviewer_a`），记录运行归属证据，并仅在工作单授权的文件范围内写入；宿主主对话已是所选角色模型时可直接执行。复用现成入口，不编造命令。新模型 CLI 仅在已核实可调用且事件可由现有包装器校验时使用。

所有外部 CLI 适配器调用（如 `claude_cli`、`cursor_agent`、`zcode_cli`）一律经过本 Skill 目录下的包装器 `scripts/run_cli.py`（各宿主用各自安装目录内的副本，绝对路径为加载本 `SKILL.md` 的目录加 `scripts/run_cli.py`），由它原样落盘证据并校验实际 provider/model。宿主原生审查路线不经包装器，模型由宿主保证，报告由主对话原样存入账本，只读核对见 `references/review.md`。`planner`、`reviewer_a`、`reviewer_b` 均为只读，不具有业务写权限。每次包装器调用使用本次全新的唯一证据目录；包装器对已存在且含文件的证据目录拒绝覆盖。

规划选路按 `roles.planner.planning_policy`。默认选可核实的原生宿主与 `planner` 的 Claude；同厂商或缺位时从独立原生模型、`reviewer_b` 的只读适配器补足，第三家也按此筛选。借用适配器不计入代码审查。不能核实、重名或同源路线不计数。

## 立项预检

立项时只对本次级别实际要用的外部角色各预检一次，不在半途才发现路线不可用（预期走 S 级免审且不委派外部实现时，可暂跳过 `reviewer_a` 预检；若冻结后不满足免审门禁需回退审查，调用前再补做预检，失败则置 `blocked`）：

- `claude_cli` 适配器：确认 `routes.json` 中配置的 `executable` 可执行（`--version`）；首次使用或 CLI 升级后，经包装器跑一次只回一个词的 canary，确认 summary `model_match=true`。
- `cursor_agent` 适配器：确认 `executable --list-models` 的输出包含 `routes.json` 中配置的请求模型 ID。
- `zcode_cli` 适配器：仅选择该可选实现路线时检查 `executable` 可执行，且独立 profile 文件存在、字段完整。

未选择的模型或可选工具不可用不阻断已选可用路线。所选路线预检不通过时，在用户授权范围内切换已核实候选路线；用户指定模型无法验证时置 `blocked`，准确记录原因。

## 角色映射说明（以 `references/routes.json` 为准）

| 角色 | 权限 | 使用级别 | 默认配置摘要（可按环境修改 `routes.json`） |
| --- | --- | --- | --- |
| `planner` | 只读 | 全级 | 按 `planning.md` 在不同厂商中选两路，重大分歧追加独立第三路。内联只计一路。 |
| `implementer` | 白名单写 | S / M / L | S/M 由主对话或 1 个子代理实现；L 级按任务与宿主可用配置从 `routes.json` 候选列表选择（默认含 DeepSeek / Sonnet / GPT Terra，GLM/ZCode 为可选），用户指定时遵循用户 |
| `reviewer_a` | 只读 | S（非免审）/ M / L | `claude_cli`（`claude-sonnet-5-5`）；S/M 在支持原生子代理指定模型的宿主内可直接原生调用 |
| `reviewer_b` | 只读 | M / L | `cursor_agent`（`grok-4.7-high`，`--expect-model "Grok 4.7 256K High"`，`--cursor-model-alias "Grok 4.7  High"`）；须与 `implementer`、`reviewer_a` 相互独立 |
| `ui_verifier` | 浏览器工具 | 按需 | 宿主可用浏览器工具；缺失时该步骤置 `waiting_capability`，其余独立步骤继续 |

> 变更日常模型示例：若日常主力切换为 Gemini 4 Neon（Medium / High）、GPT-6.2 Astra、Opus 5.5 或 Grok Build 等，只需更新 `references/routes.json` 中对应角色的 `adapter`、`model`、`tier`、`expect_model` 与 `cursor_model_aliases`，并按上节做一次 canary 预检即可。

### 历史校验记录与 cursor-agent 显示标签约束

2026-10-16 起 cursor-agent 的模型目录不再提供 Claude 模型（请求 `claude-opus-5-5-high` 返回 "Cannot use this model"），原经 cursor-agent 的 `planner` 与 `reviewer_a` 路线停用，改为经 `claude_cli`；同日经包装器调本机 `claude` CLI 的 canary 均通过（`status=ok`、`model_match=true`）。

使用 `cursor_agent` 适配器的角色（默认 `reviewer_b`）有两个已核实的完整显示标签：主标签（来自此前真实 init 记录）经 `--expect-model` 传入，另一个（来自当前 CLI 目录 `--list-models` / 真实 init 记录）经可重复的显式 `--cursor-model-alias` 传入。两个标签的精确字节（含 Grok 当前标签中 `4.7` 之后的两个 ASCII 空格）不得折叠或改写。该集合只校验显示身份，不能据此声称真实上下文容量已实测。

cursor-agent 的 `--model` 取 CLI 请求 slug，而其 system/init 事件中的 `model` 字段是显示标签而非 slug，因此 `--expect-model` 传该角色的完整显示标签，并与显式 `--cursor-model-alias` 共同组成已核实的有限完整标签集合，仅按逐字精确相等比较：不在集合内的标签（带额外前后缀、版本后缀、High/Low、Fast 变体）一律判不符。没有传 alias 时只认 `--expect-model` 单一标签，行为不变。不得 substring、startswith、宽松正则、自动清洗或自动接受新标签，也不得把 slug 用作 cursor 的 expect-model。每次新增别名必须先核对当前 CLI 目录、实际 init 或本机源码证据并记录来源，不允许任意 fallback。

## `claude_cli` 适配器调用（默认用于 `planner`、`reviewer_a`）

可执行文件取自 `references/routes.json`（默认 `~/.local/opt/node-v24.16.0-darwin-arm64/bin/claude`，2026-10-16 canary 版本 2.1.283）。用 Python subprocess 参数数组经包装器调用，禁止 `shell=True`、shell 拼接或字符串模板替换。argv 依次为：`--print`、从 UTF-8 文件读出的本次已保存工作单字符串、`--model`、该角色精确模型 ID、`--tools`、`Read,Grep,Glob`、`--restricted`、`--strict-mcp-config`、`--no-session-persistence`、`--output-format`、`stream-json`、`--verbose`。工作单字符串必须紧跟在 `--print` 之后：`--tools` 接受多个值，放在它后面的位置参数会被当成工具名吞掉。

本段只读参数仅用于 `planner` 和 `reviewer_a`，不作为写代码的执行参数。

该 CLI 没有 workspace 参数，以启动包装器时的进程工作目录作为 workspace：规划用隔离的任务材料目录；审查在 L 级为该路的隔离冻结副本，在 S/M 为基准的干净检出（见 `references/review.md`）。`--restricted` 去掉执行命令或代码的内置工具，把文件工具限制在工作目录内，并忽略用户、项目与本地 settings；`--strict-mcp-config` 跳过 MCP 服务器；`--tools Read,Grep,Glob` 只保留只读文件工具；三者共同保证只读。模型校验用缺省字段规则：system/init 事件的 `model` 字段与 `--expect-model` 逐字相等，不传 `--cursor-model-alias`。

## `cursor_agent` 适配器调用（默认用于 `reviewer_b`）

可执行文件取自 `references/routes.json`（默认 `~/.local/bin/cursor-agent`）。已实际核对 `cursor-agent --help`：`--mode` 的取值为 `plan` 与 `ask`，`plan` 是只读规划，`ask` 是只读问答。用 Python subprocess 参数数组调用，禁止 `shell=True`、shell 拼接或字符串模板替换。argv 依次为：`--trust`、`--mode`、`ask`、`--model`、该角色精确请求模型 ID、`--workspace`、本次真实工作目录、`--print`、从 UTF-8 文件读出的本次已保存工作单字符串、`--output-format`、`stream-json`。审查用 `--mode ask` 以产出直接审查报告，只读，不具有业务写权限。审查 workspace：L 级为该路隔离的冻结副本目录，S/M 为基准的干净检出；都不得包含另一路报告。报告来源兼容 `plan.md` 是为了兼容真实既有记录与异常协议形式，不要求故意用 `plan` 模式做审查。工作单字符串由调用方读出本次真实工作单文件内容后作为参数值传入，不传文件路径；包装器参数（label、requested-model、expect-model、out）由本次真实 workspace、已保存工作单与本次唯一证据目录生成，不得引用临时候选目录或固定占位路径。不修改全局配置。

## `zcode_cli` 适配器调用（可选 `implementer` 路线）

可执行文件取自 `references/routes.json`（默认 `~/.local/bin/zcode`）。argv 依次为：`--cwd`、实际候选工作目录、`--prompt`、工作单字符串、`--output-format`、`stream-json`。使用默认 headless 权限入口，不传 resume 或 continue，不使用不存在的 `--model` 参数或被忽略的 `ZCODE_MODEL`。

provider/model 只通过该子进程的环境变量 `ZCODE_PERSONAL_PROVIDER_CONFIG_FILE` 指向独立 profile 文件注入；不修改全局默认，不导出全量环境。profile 结构必须为：顶层 `schemaVersion` 等于 `1`；`config.providerConfigRules.providerRules`、`config.modelConfigRules.providerModelRules`、`config.modelConfigRules.manualProviderModelRules` 三个空规则数组；`config.defaultModelSelection.providerId`、`config.defaultModelSelection.modelId`、`config.defaultModelSelection.options.reasoningLevel`。缺少 `reasoningLevel` 即视为无效 profile。`reasoningLevel` 取 `low`、`high` 或 `max`，由规划者按任务复杂度选择；定点修复默认选 `low`。

```json
{
  "schemaVersion": 1,
  "config": {
    "providerConfigRules": {"providerRules": []},
    "modelConfigRules": {"providerModelRules": [], "manualProviderModelRules": []},
    "defaultModelSelection": {
      "providerId": "account:bigmodel-individual-coding-plan",
      "modelId": "GLM-5.3-Flash",
      "options": {"reasoningLevel": "low"}
    }
  }
}
```

ZCode 的模型校验参数：`--model-field payload.modelId`、`--provider-field payload.providerId`、`--expect-model GLM-5.3-Flash`、`--expect-provider account:bigmodel-individual-coding-plan`。显式 `--model-field`/`--provider-field` 不允许 `--cursor-model-alias`，同传时包装器报参数错误返回 2；ZCode 同事件 provider/model 仍仅与精确期望相等，不受 cursor 别名影响。`payload.modelId` 与 `payload.providerId` 必须取自同一事件并与期望精确相等；两者出现在不同事件、或缺一时，包装器判定 `model_mismatch`。

## 模型字段规则

- 缺省（不给 `--model-field`/`--provider-field`）：只认 `type` 为 `system` 且 `subtype` 为 `init` 的事件里的 `model` 字段（`cursor_agent` 为显示标签，`claude_cli` 为精确模型 ID），与 `--expect-model` 加显式 `--cursor-model-alias` 组成的已核实有限完整标签集合逐字精确相等比较。
- 显式两个字段（`zcode_cli` 取法）：model 与 provider 必须在同一事件同时出现，值与期望精确相等；任一事件只出现其一即记为不完整事件，最终判 `model_mismatch`；不允许 alias。
- user 消息或普通输出文本中出现的 model 字段不作为实际执行模型。
- 任一模型事件明确不符时，包装器立即终止子进程所在的进程组并返回 3，禁止进入下游阶段，`child_exit_code` 保留真实信号值。非 JSON 行只计数不报错。其余退出码与 `model_match` 的含义见下节。

## `run_cli.py` 证据与退出码

证据目录内：stdout 原样写 `stdout.jsonl`，stderr 原样写 `stderr.txt`；`summary.json` 为紧凑单行，记录 label、requested/observed model、去重后的 `accepted_cursor_models`（`cursor_agent` 与 `claude_cli` 为实际允许的有限完整标签集合，`zcode_cli` 为 null）、去重后的 models_seen/providers_seen、模型与 provider 事件计数、不完整事件数、exit_code、child_exit_code、termination、signal（包装器处理的第一个终止信号名，没有则为 null）、起止时间与耗时、stdout/stderr 字节数与 SHA256、usage（没有则记 `unavailable`）、status、executable、参数数量与参数数组的 SHA256。summary 不记录完整 command、prompt、环境或用户任务文本，长输入也保持紧凑。另存 `plan.md`（createPlanToolCall 携带的真实计划）与 `response.md`（根事件 `type=result` 且 `result` 为字符串时提取，兼容嵌套 `result.result`；response 可能只是计划的前言，不冒充唯一计划）。

退出码优先级：证据目录已存在且含文件返回 2 并拒绝写入；命令不存在返回 127、不可执行返回 126，status 为 `capability_unavailable`；包装器因模型明确不符主动终止子进程时返回 3（status `model_mismatch`），之后再收到信号也不改写；子进程回收之前（包括子进程已退出、包装器还在收尾时）包装器收到 SIGTERM、SIGHUP 或 SIGINT 时，立即终止子进程所在的进程组，status 记 `terminated`，返回 128 加信号值（SIGTERM 为 143），照常写 summary，避免留下无人管理的外部模型进程或丢失证据。之后的终止信号一律忽略；stdout 与 stderr 共用从该信号起算的 5 秒宽限截止时间，另开会话的后代仍占着管道时到期即停止读取或等待，在 summary 的 `error` 写明后照常收尾退出（`error` 也用于记录命令不可用的原因、无信号时 stderr 等满 10 秒仍未关闭、子进程身份无法确认等收尾说明）。包装器启动时把 SIGCHLD 恢复为默认：它被忽略时内核会自动回收子进程，退出码会丢失（被记成 0）、组号也可能被复用；万一查不到子进程，不再按旧组号清理，只在 `error` 写明。写入型实现者一路以 `terminated` 结束时，工作区可能留有被打断的半写入，记入检查点的未知副作用，先按 `references/work-order.md` 的范围验收与快照审计核对；没有任何模型事件且子进程自身退出 0 时返回 3（status `model_mismatch`，模型未验证）；子进程自身非零退出时 status 为 `child_failed`，正数退出码原样透传，被信号终止时 `child_exit_code` 记原始负值、包装器返回 128 加信号值；清理后仍取不到子进程退出码时 status 为 `child_failed`、返回 1，并在 `error` 写明。启动时已被忽略的信号保持忽略（例如 nohup 下的 SIGHUP）。子进程退出后、回收之前，包装器同样终止它所在的进程组，清掉仍留在组内的后代（例如只占着 stderr 的后代），已退出的子进程退出码不受影响；回收之前组号不会被复用，清理不会落到别的进程上。进程组清理只覆盖子进程自己的进程组，后代另开会话的不在保证内，包装器自身被 SIGKILL 时无法清理。`model_match` 只表示模型是否实际验证（见到模型事件、全部精确匹配、provider 相符、没有不完整事件），不随 status 变化。除 `ok` 外任何 status 都不满足通过门，主对话不得自动重试或继续安装，状态按能力缺失 `blocked`（运维演练例外见 `references/exceptions.md`）、审查失败或中断 `review_incomplete` 处理。以上行为由 `scripts/test_run_cli.py` 覆盖。本包装器直接 subprocess 参数数组调用子进程，不声称 OS 沙箱。
