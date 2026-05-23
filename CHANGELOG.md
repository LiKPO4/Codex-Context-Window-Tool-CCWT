# 更新日志

## 0.1.0

- 初始版本。
- 提供 Codex 全局 Hook 安装脚本。
- 支持 `UserPromptSubmit`、`Stop`、`PostCompact` 三类事件。
- 使用本地工程规则估算上下文污染度。
- 支持污染度阈值提醒和 12 轮兜底提醒。

## Unreleased

- 增加 `SessionStart` hook，改善部分接手/启动流程里 `UserPromptSubmit` 不触发导致末尾状态不显示的问题。
