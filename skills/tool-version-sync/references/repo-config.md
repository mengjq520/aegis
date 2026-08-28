# 仓库配置参考

> **按需查阅**，不是自动发现结果。当用户要求跨仓库同步时，用此清单交互确认范围。
> 默认只搜当前工作区所在的 git 仓库，不主动列出全部仓库。

## 使用方式

```
Phase 1 仓库确认:
  1. 当前目录向上找 .git → 仓库名 = base
  2. 默认只搜 base
  3. 用户说"多仓库" → 展示下方清单供选择
  4. 清单与实际不符 → 提示用户更新本文件
```

## 一、Git 仓库

| 目录 | 说明 | 远程 | 典型场景 |
|------|------|------|---------|
| `E:\projects\fa6isgit\base\` | 基础数据 & 接口模块 | origin(FA6.0) + originnew(IS6.0) | P 前缀接口模块 |
| `E:\projects\fa6isgit\pub\` | 公共模块 & RPC 层 | origin(FA6.0) | A 前缀公共模块 |
| `E:\projects\fa6isgit\hui\` | 前端主工程 | origin(FA6.0) | 通常不参与后端同步 |
| `E:\projects\fa6isgit\investment\` | 估值核算模块 | origin(FA6.0) + originnew(IS6.0) | D 前缀估值模块 |
| `E:\projects\fa6isgit\management\` | 管理模块 | origin(FA6.0) | E 前缀管理模块 |
| `E:\projects\fa6isgit\report\` | 报表模块 | origin(FA6.0) | F 前缀报表模块 |
| `E:\projects\fa6isgit\tax\` | 税务模块 | origin(FA6.0) | 税务模块 |
| `E:\projects\fa6isgit\db-tools\` | 数据库工具 | origin(FA6.0) + originnew(IS6.0) | 表结构/元数据 |

## 二、Git 远程仓库地址

| 远程名 | URL 模式 | 说明 |
|--------|---------|------|
| `origin` | `https://gitlab.hundsun.com/FA6.0/FA6.0/<repo>.git` | FA6.0 主干 |
| `originnew` | `https://gitlab01.hundsun.com/IS6.0/IS6.0/<repo>.git` | IS6.0 主干 |

完整仓库地址：

| 仓库 | `origin` (FA6.0) | `originnew` (IS6.0) |
|------|------|------|
| `base` | `https://gitlab.hundsun.com/FA6.0/FA6.0/base.git` | `https://gitlab01.hundsun.com/IS6.0/IS6.0/base.git` |
| `pub` | `https://gitlab.hundsun.com/FA6.0/FA6.0/pub.git` | — |
| `investment` | `https://gitlab.hundsun.com/FA6.0/FA6.0/investment.git` | `https://gitlab01.hundsun.com/IS6.0/IS6.0/investment.git` |
| `management` | `https://gitlab.hundsun.com/FA6.0/FA6.0/management.git` | — |
| `report` | `https://gitlab.hundsun.com/FA6.0/FA6.0/report.git` | — |
| `tax` | `https://gitlab.hundsun.com/FA6.0/FA6.0/tax.git` | — |
| `db-tools` | `https://gitlab.hundsun.com/FA6.0/FA6.0/db-tools.git` | `https://gitlab01.hundsun.com/IS6.0/IS6.0/db-tools.git` |
| `hui` | `https://gitlab.hundsun.com/FA6.0/FA6.0/hui.git` | — |

> 仅 `base`、`investment`、`db-tools` 配置了 `originnew`。其他仓库如需访问 IS 分支需手动添加 remote。

## 三、SVN 仓库

| 类型 | 路径 |
|------|------|
| **远程 URL** | `https://192.168.57.209/fund/dept2/FA6.0` |
| **本地工作副本（发布版）** | `E:\projects\fa6svn\FA6.0\Release\Sources\` |
| **本地工作副本（分支版）** | `E:\projects\fa6svn\FA6.0\branches\<年份>\` |

## 四、模块前缀 → 仓库映射

| 前缀 | 含义 | 仓库 |
|------|------|------|
| `Axxx_*` | 基础数据 | `base/` 或 `pub/` |
| `Bxxx_*` | 用户管理 | `base/` |
| `Cxxx_*` | 基金管理 | `base/` 或 `management/` |
| `Dxxx_*` | 估值核算 | `investment/` |
| `Exxx_*` | 财务会计 | `management/` |
| `Fxxx_*` | 报表 | `report/` |
| `Gxxx_*` | 估值运营 | `management/` |
| `Pxxx_*` | 接口管理 | `base/` 或 `pub/` |

## 五、外部用户自定义

分享本 skill 给他人时，需要修改的内容：

| 项目 | 当前值 | 修改方式 |
|------|--------|---------|
| 本地 Git 工作区根目录 | `E:\projects\fa6isgit\` | 全局替换为实际路径 |
| 本地 SVN 工作副本 | `E:\projects\fa6svn\FA6.0\` | 全局替换为实际路径 |
| GitLab 远程 URL | `https://gitlab01.hundsun.com/IS6.0/IS6.0/` | 替换为实际 GitLab 地址 |
| SVN 远程 URL | `https://192.168.57.209/fund/dept2/FA6.0` | 替换为实际 SVN 地址 |

> 以上 4 项是使用本 skill 前必须自定义的配置。其余文件（git-sync.md / svn-sync.md / cross-vcs-sync.md）中的示例命令也包含这些路径，全局搜索替换即可。
