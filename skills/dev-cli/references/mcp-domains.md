# 领域 → MCP 工具映射

本文件是 dev-cli 技能包**未安装 CLI 时**（MCP 模式）的领域路由对照表：把用户语义收敛到领域，再收敛到具体 MCP 工具方法名。

***

## 1. 领域与别名

| key        | 领域名       | 别名（自然语言命中）                   |
| ---------- | --------- | ---------------------------- |
| `product`  | 产品管理      | 产品、product                   |
| `story`    | 需求管理      | 需求、story、需求单、story-ops       |
| `version`  | Version管理 | 版本、version                   |
| `project`  | 项目管理      | 项目、project、wbs、risk、风险       |
| `task`     | 任务管理      | 任务、task、todo、待办              |
| `test`     | 测试管理      | 测试、test、case、用例、测分           |
| `bug`      | 缺陷管理      | 缺陷、bug、defect、问题单            |
| `pipeline` | 流水线管理     | 流水线、pipeline、ci              |
| `env`      | 环境管理      | 环境、env、environment、环境模板、环境应用 |
| `asset`    | 软件资产      | 资产、asset、制品、物料、附件、artifact   |
| `insight`  | 效能洞察      | 洞察、insight、指标、metric、报表、覆盖率  |
| `other`    | 其他        | other、misc                   |
| `default`  | 默认空间      | 默认空间、默认、default、common      |

别名只用于**入参解析**（把用户口语命中到领域 key），不参与工具归类。

***

## 2. 领域 → 工具方法映射（含中文描述）

> 先用中文描述把用户意图匹配到工具，再按工具名调用；本表检索不到时走第 3 节「兜底探测」。

| 领域       | 工具方法（中文描述）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| product  | `get_product_list`（产品列表查询，返回当前登录用户有权限的产品）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| story    | `get_story_list`（需求列表查询）`get_story_info`（需求详情查询，返回 boundTemplates）`update_story_info`（按需求编号更新需求信息）`set_story_handler`（需求分配处理人）`get_similar_demand`（查找相似需求）                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| version  | `get_version_list`（按产品、项目等条件获取 Version 列表）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| project  | `get_project_list`（按产品编号查询项目列表）`get_project_info`（项目基本信息）`get_project_member`（按项目编号查询项目成员）`get_project_mile_stone`（按项目编号查询项目里程碑）`get_project_change_record`（按项目编号查询变更记录）`get_project_check_config`（按项目编号查询变更卡点配置）`get_project_quality`（获取项目质量数据）`get_project_weekly_report_list`（按项目编号及可选日期范围分页查询项目周报快照，周报周期与查询范围有交集即命中）`get_project_workload_list`（项目工时填报情况查询）`get_wbs_list`（查询 WBS 树列表）`get_wbs_info`（获取 WBS 详情）`get_risks_list`（风险隐患列表分页查询）`get_risk_info`（查询风险详情）`get_risk_list_by_project_number`（查询风险列表）                                                                                                               |
| task     | `create_task`（创建任务单）`bind_ai_flow`（绑定任务与 AI 工作流）`get_task_list`（任务列表查询）`get_task_info`（任务详情查询）`update_task_info`（任务信息批量编辑）`start_task`（任务启动）`audit_task`（任务审核）`submit_task_workload`（填报任务工时）`get_workitem_list`（工作项列表查询）`get_personal_workload_list`（获取个人工时填报情况）`get_review_list`（按需求或任务编号查询评审记录）                                                                                                                                                                                                                                                                                                                            |
| test     | `get_case_list`（按项目编号获取用例列表）`get_case_info`（查询用例详细信息）`get_case_by_function`（按功能号查询用例）`get_case_info_by_story_num`（需求单关联的用例查询）`get_case_exec_detail_by_req_nums`（按需求单查询用例执行明细）`import_case`（导入用例）`import_lab_and_exec_case`（导入执行任务与用例执行记录）`import_analysis`（导入测分）`get_analysis_list`（按项目编号获取测分列表）`get_mind_map`（按测分编号查询测分详细脑图内容）`get_report_by_version`（按版本获取测试报告）`get_test_process_data`（按项目查询测试全流程数据）`get_project_by_account`（获取有权限的测试管理项目列表）                                                                                                                                                                               |
| bug      | `create_bug`（新增缺陷）`get_bug_list`（获取缺陷列表信息）`get_bug_info`（查询缺陷详情）`get_bug_by_story`（按需求及子需求、关联任务查询缺陷）`update_bug_info`（更新缺陷信息）`get_bug_operate_log`（按缺陷编号查询操作记录）`get_dev_bug_relations`（获取研发缺陷关联的需求、任务、现场缺陷）`get_test_omit_by_story_number`（按现场缺陷编号获取测试遗漏分析）`get_develop_omit_by_story_number`（按现场缺陷编号获取开发遗漏分析）                                                                                                                                                                                                                                                                                                               |
| pipeline | `get_pipeline_list`（获取流水线列表）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| env      | `get_environments_list`（查询环境列表）`get_environment_detail`（查询环境详情）`get_test_env_detail`（按环境名称查询测试环境详情）`get_env_template_list`（查询环境模板列表）`get_env_template_detail`（查询环境模板详情）`add_env_template`（新增环境模板）`edit_env_template`（编辑环境模板）`get_env_application_list`（查询环境应用列表）`get_env_application_message`（查询环境应用操作提示信息）`get_env_artifact_list`（查询环境应用部署包列表）`recreate_environment`（重新创建环境）`deploy_env_applications`（部署环境应用）`start_env_applications`（启动环境应用）`stop_env_applications`（停止环境应用）`restart_env_applications`（重启环境应用）`force_restart_env_applications`（强制重启环境应用）`upgrade_env_applications`（升级环境应用）`delete_env_applications`（删除环境应用） |
| asset    | `get_repository_list`（获取个人有权限的制品库列表）`get_artifact_list`（按制品库和路径查询制品）`get_materials_list`（按产品和版本获取物料列表）`get_file_download_url`（获取效能文件下载地址）`upload_file`（附件上传）                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| insight  | `get_code_coverage_data`（按项目编号查询代码覆盖率数据）`get_code_and_scan_quality`（查询代码与组件扫描情况统计）`get_codeline_over_thousand_records`（代码折算行超 1000 行提交记录报表）`get_defect_stats_by_product`（JIRA 缺陷统计报表，产品维度）`get_team_quality`（查询团队过程数据统计报表指标）`get_metric_meta`（查询维度基本信息）`get_risk_orders_list`（风险隐患评估单列表分页查询）                                                                                                                                                                                                                                                                                                                                 |
| other    | `get_issue_list`（获取问题列表）`get_issue_info`（获取问题详情）`get_user_by_credential`（效能平台的个人凭证）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

目录里出现但不属于上述任何领域的工具，运行时归入「默认空间」（`default`）。

> 本表是**候选收敛表**，不是可用性承诺；工具的有效性与实时入参以平台返回为准。

***

## 3. 兜底探测（第 2 节映射表未命中时）

第 2 节的映射表是**首选**：能按中文描述匹配到工具名就直接调用，入参以该工具自身的入参定义为准，原样透传、不做中英文映射。

只有**映射表检索不到**合适工具时（新增/未收录接口、中文描述对不上、工具名不确定），才走兜底探测：

1. `list_tool_catalog(keyword?)` —— 用关键词向平台探测候选工具目录（只返回 `name` + `description`），从结果里确定真正的工具名，**不要猜测或使用目录外的工具名**；
2. `get_tool_schema(name)` —— 取该工具的 `inputSchema`（必要时含 `outputSchema`），`name` 必须来自上一步目录；
3. `call_tool(name, arguments)` —— 执行，`arguments` 为传给目标工具的参数对象（缺省 `{}`）。禁止以 `call_tool` / `list_tool_catalog` / `get_tool_schema` 作为 `name`（套娃）。

> 已知入参且不关心出参结构时，可跳过第 2 步直接调用；但**首次调用某工具必须走第 2 步**。
>
> 这三个 meta-tool 只在客户端开启工具搜索（请求头 `enable_tool_search: true`）时才下发；若当前会话看不到它们，说明业务工具已全量直挂，按名调用、按其自身入参定义传参即可。

***

