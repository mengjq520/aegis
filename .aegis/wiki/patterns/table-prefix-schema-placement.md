# table-prefix-schema-placement

- 症状: 新需求要新增一张记录表，方案按表名的"主题语感"定了前缀和库（`tm_email_build_record` 建在 mont 库），开发前才发现该业务域的表全在另一个库，且方案要求「与那张表同事务写入」——跨库根本做不到。结果设计文档、两个版本的设计任务、ares 任务、已建出的环境表全部返工。
- 根因: 表名前缀（`TP_`/`TM_`/`TF_`/`TS_`）与达梦/Oracle schema（`ISMS6_BUSI`/`ISMS6_MONT_01`…）是绑定的分区约定，不是主题词。凭「tm=监控 → mont 库」的字面直觉选库，绕过了两条真正的判据：**该业务域既有表落在哪个库**、**方案承诺的事务边界在哪**。
- 已验证做法:
  1. 先定位业务域内相邻表：`select owner, table_name from all_tables where table_name like 'TP_EMAIL%'`，同域表的 owner 就是目标库。
  2. 再统计前缀分布确认约定：`select substr(table_name,1,3) p, count(*) from all_tables where owner='<schema>' group by substr(table_name,1,3)`。实测 ISMS6_BUSI 以 `TP_` 为主（42 张，`TM_` 仅 2 张），ISMS6_MONT_01 以 `TM_` 为主（223 张，`TP_` 仅 3 张）。
  3. 交叉验证代码落点：谁写这张表就从谁的 module 取；DDL 文件所在模块目录也指向同一结论（`TP_EMAILRESULT` 的 DDL 在 `pubmodu/.../deploy/sqls`）。
  4. 以事务边界收口：方案里凡出现「A 表与 B 表同事务」，两表必须同库同数据源；否则要么改库位，要么放弃同事务承诺——不存在第三种。
  5. 定稿后同步四处，缺一处就留一个坑：设计方案 `design_description`、**需求挂载的每个版本**的设计任务、ares/DDL 任务描述、接口文档附件。
  6. 环境里按旧方案已经建出的表与序列单独清理；这类表从未进入 ares 元数据，**清理 DDL 不进正式升级脚本**，否则会把「删掉一个不该存在于交付物的表」带给所有客户环境。
  7. MCP 数据库连接默认只读（`ORACLE_MODE=readwrite` 未开），清理/DDL 只能交付脚本给人工执行，不要在会话里假设能直接改库。
- 已拒绝做法: 按表名主题词直觉选库；只改最新版本的设计方案、不同版本设计任务仍留旧表名；把环境清理 DDL 混进升级脚本；发现库里同名不同库已并存两张表后不确认取舍就继续开发。
- 适用条件: ISMS6 任意新增表或表改名；写方模块与业务方模块不一致的表；方案中承诺「同事务」的表结构评审。
- 证据: 需求 202608130470（设计任务 T202610192874 / T202610192875，ares 任务 T202610271879）；`all_tables` 前缀分布与 `all_tab_columns`/`all_ind_columns` 实测；本会话无 `.aegis/runs` 记录（建单/方案调整会话，未走 do-task 流程）。
- 对应 Skill: `decompose-story`（`references/task-creation.md` §6：建单前扫 DDL/数据字典，补「ares」任务）
