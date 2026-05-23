## CCWT v0.1.0

首个公开版本。

### 功能

- 提供 Codex 全局 Hook 安装脚本。
- 支持 `UserPromptSubmit`、`Stop`、`PostCompact` 三类事件。
- 使用本地工程规则估算上下文污染度，不把判断交给模型。
- 支持污染度阈值提醒和第 12 轮兜底提醒。
- 提供中文 README、安装脚本和卸载脚本。

### 安装

下载 `ccwt-v0.1.0.zip`，解压后在 PowerShell 中运行：

```powershell
.\install.ps1
```

如果 PowerShell 阻止脚本运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```
