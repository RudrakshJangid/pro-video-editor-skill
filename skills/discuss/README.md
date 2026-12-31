# Discuss

用于问题分析、需求澄清与方案取舍的 Agent Skill。

An agent skill for clarifying problems, exploring options, and making evidence-based decisions.

[下载 v0.1.0](https://github.com/ChanMo/skill-discuss/releases/download/v0.1.0/discuss-v0.1.0.zip) · [所有版本](https://github.com/ChanMo/skill-discuss/releases) · [技能正文](SKILL.md) · [变更记录](CHANGELOG.md)

## 适用场景

- 目标还不清楚，需要把问题和约束讲明白。
- 已有一个方案，需要比较收益、代价和替代路径。
- 需要结合项目资料和必要的外部证据持续讨论。

**边界：**讨论请求只交付分析；转为实施后承接已经明确的授权。它不要求固定报告模板，也不替代客户端自己的模式和权限控制。

## 安装

### 下载完整技能

1. 下载上面的 ZIP 安装包并解压，得到 `discuss/` 文件夹。
2. 将整个文件夹放入你的 Agent 客户端支持的技能目录。
3. 按客户端要求刷新技能列表或重新启动，确认出现 `discuss`。

保留文件夹内全部文件，尤其是相对引用的参考资源和 `LICENSE`。若使用 GitHub 的 Source code ZIP，解压后将仓库文件夹改名为 `discuss`；安装目录名与技能内部名称保持一致。

### 使用 Git

在你选择的技能父目录中执行以下命令；若目标目录已存在，先检查本地修改，不要直接覆盖。

```sh
git clone --branch v0.1.0 --depth 1 https://github.com/ChanMo/skill-discuss.git discuss
```

### 客户端适配

技能采用 `SKILL.md` 与 YAML 元数据组织，面向支持 Agent Skills 的客户端。安装位置、技能选择方式和可用工具取决于客户端；此项目不提供模型或工具运行时。

- **Codex**：当前官方文档列出个人目录 `~/.agents/skills` 和项目目录 `.agents/skills`；部分已有环境使用 `~/.codex/skills`。选择当前环境实际识别的一处，避免重复安装。参见[官方技能说明](https://learn.chatgpt.com/docs/build-skills)。CLI/IDE 可用 `$discuss` 显式调用。
- **其他 Agent 客户端**：按其技能文档选择安装目录与调用方式。尚未进行逐客户端运行验证，不承诺所有客户端直接兼容。

本技能不会切换 Codex 的 Plan mode；客户端模式与技能工作方式分别管理。

## 使用示例

先通过客户端选择本技能，再描述目标和范围；下面也可作为自然语言提示。

```text
使用 discuss：我想把两个模块合并，先分析收益、风险和替代方案，不修改代码。
```

```text
使用 discuss：当前流程越来越慢，请先帮我区分现象、可能原因和需要补充的证据。
```

## 文件与能力要求

- `SKILL.md`

技能本身以指令为主，无需安装专用运行时或第三方库。实际任务可能需要项目文件访问、搜索、浏览器或测试工具；缺少这些能力时，应报告相应验证限制。

## 验证范围

首版完成文件结构、元数据、相对引用和下载包完整性检查。核心内容源自维护者的本地技能；尚未开展独立的跨模型、跨客户端行为评估。

修改规则时，建议用真实任务检查以下行为，记录客户端、模型、技能版本及实际结果：

- 仅讨论合并模块时，不修改文件。
- 问题和约束充分时直接分析，不重复索取已知信息。
- 明确转为实施时，延续已接受的结论和授权。

这些是维护验证场景，不是已通过的跨客户端测试结果。技能指导模型决策，不保证每次输出完全一致。

## 更新与维护

- 本仓库是该技能的源码维护入口，安装副本不自动更新。
- 更新前保留本地定制，对照[变更记录](CHANGELOG.md)，再用完整新版本替换该技能目录；回退时使用旧版本安装包。
- 三个技能独立版本化，不需要一起升级。`main` 用于日常迭代，稳定版本通过 tag 与 Release 分发。
- 提交反馈时说明技能版本、客户端和模型、最小复现场景、预期及实际行为，去除项目私密内容。
- 修改应保持技能适用边界；行为变化同时更新变更记录。保持 `SKILL.md` 为唯一执行规则来源。

维护者创建新 tag 后，可从对应版本生成安装包（替换版本号）：

```sh
mkdir -p dist
git archive --format=zip --prefix=discuss/ --output=dist/discuss-v0.1.0.zip v0.1.0
```

## 相关技能

- [UI Refine](https://github.com/ChanMo/skill-ui-refine)：用于改进已有产品界面信息组织、视觉层级与交互一致性的 Agent Skill。
- [Code Slim](https://github.com/ChanMo/skill-code-slim)：用于减少代码复杂度、清晰化执行路径，并默认保持现有行为的 Agent Skill。

## 许可证

[MIT](LICENSE) © 2026 ChanMo。复制与分发时保留许可及版权声明。
