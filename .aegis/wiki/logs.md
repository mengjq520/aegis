# Wiki Evolution Log

按时间倒序追加。Skill 回滚不得删除本文件已有条目。

- 2026-11-11 | 202611060215 | 新增 patterns/design-scope-drift（方案范围靠对话逐步收敛会连否多版；G4 正文开头先列「不变项/新增项/两两约束」三组编号条目并确认，需求给的成对约束不得自行放宽为单边可选；范围每变一次重出完整正文；设计单与开发单可分属不同处理人，账号按单所属项目用 get_project_member 解析）。同步改 design-proposal.md §3、task-creation.md §3.3，aegis-skill-gate PASS | Accepted |
- 2026-10-27 | 202608130470 | 新增 patterns/table-prefix-schema-placement（表名前缀与 schema 是绑定约定，不是主题词；选库先查同域表 owner + 前缀分布 + 代码落点，再用「同事务必须同库」收口；定稿须同步设计文档/所有版本设计任务/ares 任务/接口文档；环境残留表清理不进 upgrade 脚本；MCP 默认只读，DDL 交人工） | -
- 2026-09-20 | sync-202608311353 | 新增 patterns/aegis-runs-active-slot-lockout（runs 活动位是全局单例：单条陈旧非 in-progress 记录、或零 in-progress 记录，都会让写入门禁全拒；自检须喂真实 JSON 跑真实 Hook，勿用简化正则；worktree 提交会静默绕过主仓 runs 闸门，属 Gate bypass 不可取） | -
- 2026-09-18 | T202609100692-1 | 新增 patterns/see-deploy-param-addition（deploy.xml field + 模板 ${} 占位符两处配对；未定义占位符集合未扩大即可）、patterns/xml-crlf-byte-safe-edit（CRLF XML 字节保真编辑 + 四条自证断言）、patterns/tuning-point-misattribution（调优点误判：并发上限在调用端本地池而非被调端 RPC 提供方池） | -
- 2026-09-07 | complexConInfoPerfFix | 新增 patterns/perf-tree-full-scan（O(N²) 建树性能陷阱 + 分阶段计时定位 + O(N) 映射建树） | -
