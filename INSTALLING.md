# Aegis 安装指南

## 两种使用场景

| 场景        | 说明                                                |
| ----------- | --------------------------------------------------- |
| A. 框架维护 | 在 `aegis-platform` 本身开发/维护框架资产（已就绪） |
| B. 业务项目 | 将框架部署到其他业务项目（投资监督系统等）          |

---

## A. 验证现有安装（aegis-platform 本身）

`aegis-platform` 是架构级框架源仓，本仓库自身不需要 `.claude/` 运行时目录。运行以下命令只校验源资产，不会在当前仓库生成 `.claude/`：

```bash
python3 .aegis/sync.py    # 校验源资产，不生成本地 .claude/
python3 .aegis/doctor.py  # 自检源资产
```

确认环境变量：

```bash
echo "KEY: ${HUNDSUN_DEVOPS_ACCESS_KEY:+已设置（隐藏）}"
# 未设置时加入 ~/.zshrc：
# export HUNDSUN_DEVOPS_ACCESS_KEY=<your-key>
```

---

## B. 部署到新业务项目

一期只支持安装到目标项目的 `.claude/` 目录。推荐使用桌面安装器；脚本方式保留给自动化或无图形环境。`.claude/` 只属于被安装的业务项目，不属于当前框架源仓。

### 桌面安装器（推荐）

```bash
python3 .aegis/installer_gui.py
```

界面流程：

1. 检测本机是否已安装 Claude Code（`claude --version`）。
2. 选择目标项目目录。
3. 点击“安装”，将 Aegis 提示词框架安装到目标项目 `.claude/`。
4. 点击“项目初始化”，生成项目 `rules/project.md`，并绑定到 `.claude/rules/project.md`。

### 脚本安装

选择适合你平台的脚本，三者功能完全相同。

### macOS / Linux — `install.sh`

```bash
# 1. 预览（不写入）
bash install.sh /path/to/your-project --dry-run

# 2. 正式部署
bash install.sh /path/to/your-project

# 3. 覆盖已有文件（版本升级时）
bash install.sh /path/to/your-project --force
```

### Windows — `install.ps1`

```powershell
# 首次运行：先允许本地脚本执行（管理员 PowerShell）
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 1. 预览（不写入）
.\install.ps1 C:\path\to\your-project -DryRun

# 2. 正式部署
.\install.ps1 C:\path\to\your-project

# 3. 覆盖已有文件（版本升级时）
.\install.ps1 C:\path\to\your-project -Force
```

> **Windows 说明**：`hooks/*.sh` 需要 Git Bash 或 WSL 才能运行。
> 在 Cursor 中设置默认终端为 Git Bash：
> `Settings → Terminal › Default Profile: Windows → Git Bash`

### 有 Python 时（三端通用） — `.aegis/deploy.py`

```bash
python3 .aegis/deploy.py /path/to/your-project --dry-run
python3 .aegis/deploy.py /path/to/your-project
```

---

## 部署内容

| 目录/文件                     | 说明                           |
| ----------------------------- | ------------------------------ |
| `.claude/commands/`           | 16 个斜杠命令                  |
| `.claude/agents/`             | 6 个专家 agent                 |
| `.claude/skills/`             | 4 个核心 skill                 |
| `.claude/workflows/`          | 7 个 JS 编排脚本               |
| `.claude/hooks/`              | 安全护栏脚本                   |
| `.claude/rules/`              | Claude Code 规则               |
| `.claude/output-styles/`      | 输出风格                       |
| `.claude/claude.md`           | 会话上下文（需编辑）           |
| `.claude/claude.local.md`     | 个人本地会话覆盖（gitignored） |
| `.claude/settings.json`       | hooks + 权限声明               |
| `.claude/settings.local.json` | 个人本地权限覆盖（gitignored） |
| `.claude/statusline`          | 状态栏配置                     |
| `.mcp.json`                   | dev-hub MCP 配置               |
| `CLAUDE.md`                   | 项目上下文模板（**需编辑**）   |
| `.aegis/runs/`                | 任务运行记录目录               |
| `.aegis/memory/`              | 经验知识库目录                 |
| `rules/project.md`            | 项目初始化生成的项目规则       |

---

## 部署后必须做的事

### 1. 编辑 `CLAUDE.md`

这是 Claude Code 每次会话都会读取的文件，填写 TODO 部分：

```markdown
## 项目简介

<你的系统的业务背景>

## 技术栈

- 后端：Java 17 + Spring Boot 3.x + MyBatis
- 数据库：Oracle 19c
- 构建：Maven 3.8
- 分支：main / feature/RW-_ / hotfix/_
```

### 2. 设置环境变量

**macOS / Linux**

```bash
export HUNDSUN_DEVOPS_ACCESS_KEY=<your-key>
# 永久生效：
echo 'export HUNDSUN_DEVOPS_ACCESS_KEY=<your-key>' >> ~/.zshrc
source ~/.zshrc
```

**Windows PowerShell**

```powershell
# 临时
$env:HUNDSUN_DEVOPS_ACCESS_KEY = "<your-key>"

# 永久（写入用户环境变量）
[System.Environment]::SetEnvironmentVariable(
    "HUNDSUN_DEVOPS_ACCESS_KEY", "<your-key>", "User"
)
```

### 3. 项目初始化（使用桌面安装器时）

点击“项目初始化”，安装器会根据项目结构生成 `rules/project.md`，并同步到 `.claude/rules/project.md`。已有规则默认不覆盖，如需重生成，勾选“覆盖已有文件”。

### 4. 打开 Cursor 开始工作

```
/do-today       → 拉取今日待办，选择任务
/do-task RW-xxx → 进入单任务闭环
```

---

## 版本升级

```bash
# macOS/Linux
bash install.sh /path/to/your-project --force

# Windows
.\install.ps1 C:\path\to\your-project -Force
```

> `--force` 会覆盖 `CLAUDE.md`，提前备份你对它的修改。

---

## 常见问题

**Q: hooks 找不到 / SessionStart 报错**

确认 Cursor / Claude Code 的工作目录是包含 `hooks/` 的项目根目录（不是子模块目录）。

**Q: MCP dev-hub 调用失败**

1. 确认 `HUNDSUN_DEVOPS_ACCESS_KEY` 已设置（重启终端后生效）
2. 网络能访问 `https://dev.hundsun.com`
3. 检查 `.mcp.json` 的 `url` 字段

**Q: Windows 上 hooks 不执行**

在 Cursor Settings 中将默认 Shell 改为 **Git Bash**，不要用 PowerShell 或 cmd。

**Q: 想给业务项目加专属 pattern**

在业务项目中创建 `workflows/patterns/*.yml`，不会被 `--force` 覆盖。
参考 `aegis-platform/workflows/patterns/add-db-field.yml` 格式。
