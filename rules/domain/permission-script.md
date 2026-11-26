---
description: 权限脚本生成、菜单、接口权限、tsys_menu、tsys_trans
alwaysApply: false
---

# 权限脚本生成规范

[LOAD-WHEN]
- 新增或修改 RPC/HTTP 接口
- 新增菜单、页面入口或可访问静态页

[约束]
- RPC 使用完整权限资产：tsys_menu、tsys_trans、tsys_subtrans、tsys_subtrans_relurl、tsys_role_right。
- HTTP 使用增量权限资产：tsys_subtrans、tsys_subtrans_relurl、tsys_role_right。
- parent_code、ctrl_flag、menu_url、order_no 未确认前禁止生成。
- menu_url 必须是前端路由，不得是静态文件、本地路径或 file URI。
- oracle、dm、oboracle、gaussdbopengauss 四套齐全；DM 使用 GBK，其余 UTF-8。
- 脚本进入对应 module-server/deploy/sqls/{db}/bizframe/{version}，禁止进入 isms6-system-database。
- 脚本幂等，不含数据库客户端元命令。

## 决策

| 场景 | 资产 |
|---|---|
| 新增 RPC + 菜单入口 | 完整五表权限脚本 |
| 新增 HTTP API | 增量三表权限脚本 |
| 只改内部实现且协议/URL不变 | 不新增权限脚本，记录判断依据 |

## 关键字段

- menu_url：前端路由。
- parent_code：父菜单编码。
- ctrl_flag：是否在本系统前台可见可用。
- login_flag：主页面入口通常为 1，按钮/API 按现有模式。

## 命名

`{YYYYMMDD}_DML_TsysMenu_{trans_code}_v{序号}.sql`

[DISCLOSE-WHEN]

确认要生成或修改权限 SQL 后，必须读取 `.claude/references/rules/permission-script-examples.md`。

[常见错误]
- 只改 Java 不补权限资产。
- HTTP 套 RPC 完整模板。
- menu_url 使用静态文件或本地路径。
- 只生成单库或忽略 DM 编码。
