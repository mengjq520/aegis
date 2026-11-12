# dev-cli 技能包

研发效能平台统一入口技能，按能力域组织，支持 **CLI 模式** 与 **MCP 模式** 双模式路由：

- **CLI 模式**（已安装 dev-cli）：走 `dev-cli <子命令>`，能力最全；
- **MCP 模式**（未安装 dev-cli）：按 [references/mcp-domains.md](references/mcp-domains.md) 的领域→工具映射调用效能 MCP。

用法与命令细节见 [SKILL.md](SKILL.md)。

***

## 1. 前置条件（二选一，必须满足其一）

| 路径            | 前提                                                   | 可用能力                                          |
| ------------- | ---------------------------------------------------- | --------------------------------------------- |
| **A. CLI 模式** | 已安装 dev-cli，且 desktop-client 在线（`dev-cli login` 可拉起） | 全部：工作流执行、工作待办处理、工作区管理、MCP 接口调用                |
| **B. MCP 模式** | **不安装** dev-cli，但已在 AI 工具中配置效能 MCP                   | 12 个业务领域的数据查询与写操作；工作流执行 / 工作待办 / 工作区管理**不可用** |

两条都不满足时本技能没有可用通道，须先按第 2 节或第 3 节完成其一。

### 模式判定

```
dev-cli --version
├─ 成功（exit 0）        → CLI 模式（路径 A）
└─ 失败（命令不存在/非 0） → MCP 模式（路径 B）
```

判定结果在本次会话内缓存，不重复探测；用户显式指定"用 MCP"时可跳过探测。

### 降级边界（MCP 模式下必须显式告知用户）

- 工作流执行（本地编排依赖 desktop-client 的 WS 与产物归档）；
- 工作待办 / 通知的查询与处理（无对应 MCP 工具）；
- 工作区绑定与初始化（依赖本地 `.dev-cli/workspace.json`）。

***

## 2. 路径 A：安装效能 CLI（dev-cli）

### 2.1 安装

**Windows PowerShell（推荐）**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://dev.hundsun.com/devops-ai/cli/latest/install.ps1 | iex"
```


> - 在线安装脚本会自动检测 Node.js（>= 20）/ WebView2 / Claude Code 环境，并下载 dev-cli 与 desktop-client.exe 到 `~/.devops/`。
> - **云内环境**把域名换成云内地址（云外 `https://dev.hundsun.com`，云内 `http://cloudindev.hundsun.com`），或设置 `DEVOPS_CLI_RELEASE_BASE` 覆盖下载源。

### 2.2 验证与登录

```bash
dev-cli --version                 # 验证安装成功
dev-cli login -u <域账号>          # 登录（顺带拉起 desktop-client，CLI 模式运行时前置）
```

### 2.3 绑定工作区（仅工作流执行 / 同步需要）

```bash
cat .dev-cli/workspace.json       # 读到 workspaceId 即已绑定 → 直接沿用，不要 init
dev-cli workspace list            # 仅确认未绑定时才执行
dev-cli init <WS编号>              # 仅确认未绑定时才执行
```

> 查询类场景（通知用 `--workspace-no <WS编号>` / `all`，工作项 `items` 天然查全部）无需 init。
> `dev-cli init` 会把本技能包同步到当前目录 `.claude/skills/dev-cli/`，`dev-cli init --sync` 可强制覆盖刷新。

***

## 3. 路径 B：配置效能 MCP

### 方式 1：自动生成（推荐，需已装 dev-cli 或 desktop-client）

执行 `dev-cli init` 后，客户端会在工作区根目录自动生成/调和：

- `.mcp.json` —— 追加 `dev-hundsun`（streamable-http）服务；
- `.claude/settings.local.json` —— 追加信任项 `enabledMcpjsonServers: ["dev-hundsun"]`。

已有的其他 MCP 服务（如 `user-mcp`）会原样保留，仅同名内置服务 `dev-hundsun` 被覆盖刷新；登录后 `devops_access_key` 为真实值。

### 方式 2：手工配置（完全不装 dev-cli）

在工程根目录新建 `.mcp.json`：

```json
{
  "mcpServers": {
    "dev-hundsun": {
      "type": "streamable-http",
      "url": "https://dev.hundsun.com/openapi/apis/v1/mcp",
      "headers": { "devops_access_key": "<access_key>" }
    }
  }
}
```

并在 `.claude/settings.local.json` 中信任该服务：

```json
{
  "enabledMcpjsonServers": ["dev-hundsun"]
}
```

> - 域名按环境替换：云外 `https://dev.hundsun.com`，云内 `http://cloudindev.hundsun.com`，端点路径以平台实际下发为准。
> - `<access_key>` 为效能平台访问凭证：已装 dev-cli 时，`dev-cli login` 后可从 `~/.devops/config.json` 的 `session.access_key` 读取；未装时请向平台管理员获取。

***

## 4. 验证是否就绪

| 检查项   | CLI 模式                              | MCP 模式                                  |
| ----- | ----------------------------------- | --------------------------------------- |
| 通道可用  | `dev-cli --version` 返回版本号           | AI 工具能列出效能 MCP 工具（如 `get_product_list`） |
| 认证生效  | `dev-cli ai-work items --json` 返回数据 | 调用 `get_product_list` 返回产品列表而非鉴权错误      |
| 无鉴权错误 | 无 `缺少 access_key` / 401             | `devops_access_key` 已替换为真实值，无占位符        |

常见问题：

- `无法连接到 desktop-client` —— CLI 模式运行时前置缺失，执行 `dev-cli login -u <域账号>` 拉起客户端；
- 工具调用返回未授权 —— 检查 `devops_access_key` 是否为真实值、是否已过期；
- 看不到效能工具 —— 检查 `.mcp.json` 是否在工程根目录、`.claude/settings.local.json` 是否已信任该 MCP 服务，重启 AI 工具后重试。

***

## 5. 技能包结构

```
dev-cli/
├── SKILL.md                  # 技能主入口：路由优先级、双模式路由、子命令与执行原则
├── README.md                 # 本文件：前置条件、CLI 安装、MCP 配置
└── references/
    └── mcp-domains.md        # 领域别名、领域→工具方法映射（含中文描述）、兜底探测
```

