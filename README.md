# Codex Context Window Tool（CCWT）

Codex Context Window Tool（简称 CCWT）是一个用于 Codex 的上下文窗口辅助工具。

这是一个 Codex 全局 Hook。它会在每轮对话中用工程规则估算“上下文污染度”，并提示你当前对话是否已经适合迁移到新窗口。

它不是简单计算“第几轮对话”，也不是让 AI 自己判断上下文是否混乱。它会在本地脚本里根据轮次、长输出、错误日志、diff、代码块、文件路径、任务切换、上下文压缩等信号打分。

## 效果

每轮对话末尾会出现类似下面的状态：

```text
当前是第 3 轮对话，上下文污染度 39/100。
```

当污染度变高时，会追加建议，例如：

```text
当前是第 8 轮对话，上下文污染度 68/100。
上下文污染度偏高，建议准备收尾或在后续开启新对话窗口。
```

## 它解决什么问题

Codex 长对话里有两类常见问题：

1. 只看轮次不准确。有些轻量聊天 12 轮也没问题，有些复杂项目 7-8 轮已经很重。
2. 只看上下文窗口占用率也不准确。Codex 压缩上下文后，占用率可能下降，但旧上下文干扰、摘要损耗、任务切换痕迹仍然存在。

所以这个 Hook 维护的是“上下文污染度”，不是单纯的 token 百分比。

## 打分规则

Hook 会为每个 `session_id` 保存本地状态：

```text
%USERPROFILE%\.codex\hook-state\context_pollution_guard.json
```

污染度会根据这些信号增加：

- 对话轮次增加
- 用户输入很长
- Assistant 回复很长
- 出现 `error`、`warning`、`failed`、`traceback`、`diff`、`patch`、`log` 等关键词
- 出现测试、构建、发布、回滚等重工程场景
- 出现较多文件路径或代码块
- 检测到可能的任务切换
- 发生上下文压缩

上下文压缩不会让污染度清零，而是按下面的方式处理：

```text
score = score * 0.72 + 8
```

这表示压缩能减轻窗口压力，但也会带来摘要损耗，所以污染度只会部分下降。

## 默认阈值

默认阈值如下：

```text
0-44：只显示状态
45-64：轻提醒，说明上下文开始偏重
65-79：建议准备收尾或开启新对话
80-100：强提醒，建议开启新对话窗口
第 12 轮及以后：即使污染度不高，也会兜底提醒留意上下文负担
```

如果你想调整阈值，安装后编辑：

```text
%USERPROFILE%\.codex\hooks\context_pollution_guard.py
```

找到这几行：

```python
SOFT_SCORE = 45
WARN_SCORE = 65
HARD_SCORE = 80
FALLBACK_TURNS = 12
```

## 安装步骤

### 第 1 步：解压压缩包

把 `context-pollution-guard-hook.zip` 解压到任意目录。

例如解压到桌面后，你会看到这些文件：

```text
README.md
install.ps1
uninstall.ps1
hooks.json.template
hooks\context_pollution_guard.py
```

### 第 2 步：打开 PowerShell

进入解压后的目录。

一种简单方式：

1. 打开解压后的文件夹。
2. 在文件夹空白处按住 `Shift` 并点击鼠标右键。
3. 选择“在终端中打开”或“在 PowerShell 中打开”。

### 第 3 步：运行安装脚本

在 PowerShell 里运行：

```powershell
.\install.ps1
```

如果 PowerShell 提示脚本被策略阻止，改用：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### 第 4 步：确认安装位置

安装脚本会写入这些文件：

```text
%USERPROFILE%\.codex\hooks.json
%USERPROFILE%\.codex\hooks\context_pollution_guard.py
```

如果你原来已经有全局 `hooks.json`，安装脚本会先自动备份，备份文件名类似：

```text
hooks.json.bak-context-pollution-guard-20260523-191200
```

### 第 5 步：在 Codex 里信任 Hook

安装后打开 Codex。

1. 进入左侧“钩子”页面。
2. 找到新出现的 Hook。
3. 如果显示需要信任，点击信任。
4. 如果没有显示需要信任，说明当前定义可能已经被信任，可以直接测试。

如果页面里没有看到 Hook，可以重启 Codex 再看一次。

### 第 6 步：测试

新开一个对话，随便发送一句：

```text
测试
```

如果生效，回复末尾应该出现类似：

```text
当前是第 1 轮对话，上下文污染度 1/100。
```

同时，回复附近的“钩子摘要”里通常也会显示 Hook 已运行。

## 使用了哪些 Codex Hook 事件

这个包会安装四个全局 Hook：

```text
SessionStart
UserPromptSubmit
Stop
PostCompact
```

它们分别负责：

- `SessionStart`：在新会话开始时注入一次末尾状态显示规则，兼容某些“接手项目”流程不触发普通用户提交事件的情况。
- `UserPromptSubmit`：在你提交消息时增加轮次、计算用户输入带来的污染度，并把当前状态显示到回复末尾。
- `Stop`：在 Assistant 回复结束后，根据回复长度、日志、错误、diff、代码块等信号更新污染度。
- `PostCompact`：在 Codex 压缩上下文后记录压缩损耗。

## 卸载步骤

进入解压目录，运行：

```powershell
.\uninstall.ps1
```

卸载脚本会删除：

```text
%USERPROFILE%\.codex\hooks\context_pollution_guard.py
%USERPROFILE%\.codex\hook-state\context_pollution_guard.json
```

注意：卸载脚本不会直接删除 `%USERPROFILE%\.codex\hooks.json`，因为你可能还有其他 Hook。你可以手动编辑它，或者恢复安装时生成的备份文件。

## 常见问题

### 1. 为什么钩子摘要显示运行了，但聊天末尾没有提示？

Codex Desktop 对 `systemMessage` 的展示不一定会显示成聊天正文。这个包同时使用了 `SessionStart` 和 `UserPromptSubmit` 的 `hookSpecificOutput.additionalContext`，让本轮回复末尾输出一行状态。如果你用的是旧版本包，请重新安装新版。

### 2. 为什么不直接用上下文窗口百分比？

因为上下文压缩后，窗口占用率会下降，但旧上下文干扰、摘要损耗和任务切换痕迹并不会消失。这个 Hook 关注的是“污染度”，不是“当前窗口占用率”。

### 3. 会不会额外消耗很多 token？

每轮只注入一条很短的状态显示指令和一行状态文本，主要计算都在本地 Python 脚本完成，不让模型参与判断。

### 4. 可以改成更敏感或更宽松吗？

可以。调整 `SOFT_SCORE`、`WARN_SCORE`、`HARD_SCORE` 和 `FALLBACK_TURNS` 即可。

## 维护计划

后续可以继续改进：

- 更细的任务切换识别
- 针对不同项目类型使用不同阈值
- 更友好的安装器
- 更丰富的状态展示
- 与 Codex 本地 usage/state 数据结合，但避免把判断交给模型
