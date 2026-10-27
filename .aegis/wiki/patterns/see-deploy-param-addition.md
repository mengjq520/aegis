# see-deploy-param-addition

- 症状: 现场需要调整某项运行参数（线程池、超时、路径等），但该值在部署模板里硬编码；客户现场调不了，重新部署即被覆盖。
- 根因: ISMS6 的 SEE 部署参数是「两处配对」结构——`deploy/deploy.xml` 的 `<field>` 定义部署界面上的参数，`deploy/template/**/application.properties` 用 `${field_name}` 取值。只改一处无效：只加 field 不产生替换；只改占位符则占位符无来源、不会被解析。
- 已验证做法:
  1. 先找同类先例：`git log -- <模块>/.../deploy/deploy.xml`，锁定该模块既有参数（如 `rpc_protocol_timeout`）的字段属性组合，逐字沿用。
  2. 在 `deploy.xml` 目标字段后新增 `<field name="..." label="中文标签" type="input" visible="true" required="true">默认值</field>`。
  3. 在 `deploy/template/**/application.properties` 把硬编码值改为 `${同名占位符}`。
  4. 断言「占位符名 ∩ field name」全等，且**未定义占位符集合较改动前未扩大**——`appType`/`appName`/`version`/`svc_zookeeper_connect_string` 等框架级变量本就不在 deploy.xml 中（由部署工具 `<basic>` 段或系统级变量注入），属既有约定，不要把「集合里有未定义项」误判为缺陷，只需断言集合未变大。
  5. 新参数默认值取「与现状一致」，未填写时行为零变化，避免默认行为漂移。
  6. 成对约束的参数（如 corePoolSize ≤ maxPoolSize）应成对暴露，否则现场可调出非法组合。
  7. 出包后解 ZIP 抽验 `deploy.xml` 与模板，确认改动真进入交付物，而非只落在源码树。
- 已拒绝做法: 只改 `deploy.xml` 不加占位符；只改模板不加 field；顺手把新参数默认值调大（属行为变更，须单独确认）；顺手改其它模块的同名键。
- 适用条件: ISMS6 各 `*-server` 模块的 `deploy/` 目录；新增或调整任何现场可调参数。
- 证据: `.aegis/runs/T202609100692-1.md`；先例提交 `1319b8422`（T202604154516-1 新增 `rpc_protocol_timeout`，同构 2 文件 2 行）
- 对应 Skill: 无（具备复用价值，可走 add-capability 提议）
