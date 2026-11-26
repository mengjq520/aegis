# etlmodu（调度系统任务）

未写出的不是闸门。

- 【强制】新增系统任务（`sys_*` 任务）必须同时改四处：`TaskNode` 常量、`SysJob#sys` 分发分支、`SysSchedulerPlan` 执行方法、`src/main/resources/job/SysJobs.xml` 注册 `<Task>` 一行。只改前三处任务不会出现在调度列表，属未完成。
- 【强制】任务需要参数时，同步在 `src/main/resources/job/ParamDefinition.xml` 增加 `<DataList>`；无参数不得凭空增加。
- 【强制】系统任务注册一律走 `SysJobs.xml`，禁止为其编写 `TS_Scheduler_Job` / `TS_Scheduler_Param` 的种子 DML 或 DDL。仓库历史提交（如 `09ab6221`、`a631b297`、`89ad7a42`）均无 SQL 脚本。
- 【强制】`SysJobs.xml` 为 UTF-8、CRLF 换行、无 BOM、末行无换行。编辑必须字节保真：保留 CRLF、不加 BOM、不改变末行换行状态；该项目对 XML 有写入护栏，禁止直接整文件重写。
- 【强制】`SysSchedulerPlan` 中注入其他模块的 `@CloudService` 使用 `@CloudReference(group = "isms6", version = "v")`，与本模块既有写法一致，不改为 `@Autowired`。

---

## 典型改动清单

```text
isms6-etlmodu-server/src/main/java/.../entity/TaskNode.java             新增 sys_xxx_task 常量
isms6-etlmodu-server/src/main/java/.../job/SysJob.java                  sys() 增加分发分支
isms6-etlmodu-server/src/main/java/.../job/SysSchedulerPlan.java        新增执行方法 + 注入 RPC 服务
isms6-etlmodu-server/src/main/resources/job/SysJobs.xml                 注册 <Task> 一行
isms6-etlmodu-server/src/main/resources/job/ParamDefinition.xml         仅在有参数时修改
```

## 常见错误

- 只加 `TaskNode` 常量与 `SysJob` 分支，漏 `SysJobs.xml`，任务在调度平台不可见。
- 为系统任务补建 `TS_Scheduler_Job` 的 DML 种子脚本，与仓库既有做法不符。
- 用普通文本编辑器改写 `SysJobs.xml`，把 CRLF 换成 LF 或加上 BOM，产生整文件 diff。
