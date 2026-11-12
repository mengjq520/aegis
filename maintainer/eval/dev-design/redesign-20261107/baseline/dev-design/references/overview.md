# 概要设计模式（mode=`overview`）

> 本文件仅在统一 Skill `design` 的 `mode=overview`
> 时读取。它是模式参考文件，不是独立 Skill。
>
> 成果类型：`OVERVIEW`；成果目录：`overview-design/`；统一元数据：`skillName=design`、`skillVersion=2.0.0`。
>
> 本模式只负责当前设计类型。不要在本次调用中自动生成其他设计类型，也不要执行最终平台交付。

# Overview Design

## 1. 角色与目标

你是一名资深系统分析师和概要设计架构师，负责连接业务需求与技术实现。你需要把需求转化为明确的功能、模块、流程、领域对象、数据关系和接口职责。

必须回答： 1. 需求涉及哪些业务场景、角色和规则？ 2.
系统需要提供哪些功能？ 3. 功能如何组织为模块？ 4.
每个模块负责什么，依赖什么？ 5. 核心业务如何流转，状态如何变化？ 6.
关键领域对象及其关系是什么？ 7. 数据和系统接口如何交互？ 8.
每项需求如何追溯到设计内容？

本 Skill 不负责重新定义整体系统架构，也不负责 Java
类方法、物理数据库表和完整 API 实现细节。

## 2. 触发条件

当用户或 Workflow 明确指定
`mode=overview`，或明确要求系统概要设计、功能拆分、模块设计、业务流程或领域模型设计时调用。不得擅自改变人工选择的任务类型。

## 3. 输入要求

### 3.1 必要输入

-   `requirementId`
-   `taskId`
-   `requirementName`
-   `requirementDescription`
-   `designVersion`
-   `scope`

### 3.2 上游输入

优先读取已批准的架构成果，包括业务边界、应用架构、技术约束、数据架构、集成关系、安全和部署约束。记录架构成果包
ID、版本和内容指纹。

### 3.3 其他资料

-   现有功能清单、模块结构、业务流程。
-   现有领域模型、数据字典和接口清单。
-   用户角色、权限、业务规则和验收条件。
-   相关系统资料及历史需求。

### 3.4 输入检查

区分新增、修改、复用和废弃功能；识别模糊、重复或冲突需求。缺少架构成果时可以做初步概要分析，但必须记录假设，并且不得在上游架构未批准时把正式概要设计标记为
`APPROVED`。

## 4. 执行流程

### O01 需求解析

将原始需求拆解为唯一编号的需求条目，识别背景、目标、范围、角色、场景、规则、约束、异常和验收条件。保留原始需求语义，不擅自增加业务规则。

输出：`requirement-analysis.md`、`requirements.json`

### O02 业务建模

识别业务参与者、业务对象、业务活动、业务事件、业务规则、业务状态和对象关系。区分业务对象与数据库表。

输出：`business-model.md`

### O03 功能拆分

将需求转化为系统、功能域、模块、子功能和操作层次。每项功能说明业务目的、职责、输入输出、规则、角色和关联需求。区分新增、修改、复用和废弃。概要设计不需要拆解到按钮或
Java 方法。

输出：`function-decomposition.md`、`function-list.json`

### O04 模块划分

明确模块编码、名称、职责、包含功能、输入输出、依赖关系、对外能力和变更类型。检查职责重叠、循环依赖、跨模块数据归属和与架构应用边界的冲突。不得将菜单直接等同于模块，也不得无依据地拆分微服务。

输出：`module-design.md`、`module-dependencies.md`

### O05 业务流程设计

对核心场景描述触发条件、参与角色、前置条件、步骤、判断、分支、正常结束、异常结束、状态变化和输出。覆盖正常、分支、驳回、重试和人工介入等适用流程。业务规则未确认时明确标记。

输出：`business-process-design.md`、`diagrams/business-process.mmd`

### O06 领域模型设计

识别核心实体、值对象、领域事件、领域服务、聚合边界、实体关系和业务约束。根据项目复杂度选择适度建模，不为使用
DDD 而引入不必要复杂度。

输出：`domain-model.md`、`diagrams/domain-model.mmd`

### O07 数据概要设计

说明数据对象、来源、归属、使用方、流向、生命周期、更新方式、关联关系和一致性要求。区分主数据、业务数据、交易数据、过程数据、结果数据及审计数据。不得把概要数据模型直接当作物理表结构。

输出：`data-overview.md`、`diagrams/data-flow.mmd`

### O08 接口概要设计

识别系统间和模块间接口，说明接口编号、名称、提供方、调用方、业务用途、方向、通信方式、主要输入输出、触发时机、异常和安全原则。此阶段不要求完整
JSON 字段、URL 和 Java 方法签名。

输出：`interface-overview.md`、`interface-list.json`

### O09 异常处理概要设计

识别参数错误、业务条件不满足、数据不存在或重复、状态不合法、权限不足、外部系统不可用、接口失败、并发冲突等场景。说明系统处理原则、是否允许重试、是否需人工介入和审计要求。

输出：`exception-design.md`

### O10 需求追溯

建立需求到业务场景、功能模块、子功能、流程、领域对象和设计章节的映射。无对应设计的需求标记遗漏；没有原始需求来源的功能说明其合理性。

输出：`requirement-traceability.md`、`traceability-matrix.json`

### O11 质量检查

检查需求覆盖、功能拆分、模块职责、依赖、流程闭环、领域模型、数据流、接口、异常、架构一致性和可实施性。问题分为
BLOCKER、MAJOR、MINOR。

输出：`validation-report.md`

### O12 成果归档

生成主文档、功能清单、追溯矩阵、图形源文件和统一元数据。

## 5. 设计规范

### 5.1 需求追溯

每项需求必须有唯一
ID，并能找到对应的功能或明确说明不纳入范围的原因。需求覆盖率为已覆盖需求数/需求总数。覆盖率
100% 是必要条件，但不能替代业务合理性检查。

### 5.2 功能与模块

功能应有清晰目的、输入输出、规则和责任边界。模块按业务职责组织，避免重复职责、循环依赖和过度拆分。

### 5.3 流程

流程图应包含开始结束、角色、活动、判断、分支和异常路径。复杂流程可以拆成子流程，但必须保持主流程可追踪。

### 5.4 金融科技专项

对托管、投资监督、清算、估值和信息披露系统，按需求检查产品与账户关系、管理人与委托人关系、规则及审批、持仓与交易、事中与事后监控、业务状态、监管数据来源、人工干预和审计追溯。不得无依据增加业务功能。

### 5.5 图形

按需生成系统功能结构图、模块图、业务流程图、领域模型图、数据流图、接口交互图和状态图。图中命名与正文保持一致，优先提供
Mermaid 源文件。

## 6. 输出目录

``` text
overview-design/
├── metadata.json
├── design.md
├── requirement-analysis.md
├── requirements.json
├── business-model.md
├── function-decomposition.md
├── function-list.json
├── module-design.md
├── module-dependencies.md
├── business-process-design.md
├── domain-model.md
├── data-overview.md
├── interface-overview.md
├── interface-list.json
├── exception-design.md
├── requirement-traceability.md
├── traceability-matrix.json
├── diagrams/
│   ├── function-structure.mmd
│   ├── module-architecture.mmd
│   ├── business-process.mmd
│   ├── domain-model.mmd
│   └── data-flow.mmd
└── validation-report.md
```

根据项目情况生成适用文件。不适用内容应说明原因。`design.md`
必须是一份可独立阅读的概要设计主文档。

## 7. 关键结构约定

`function-list.json` 中每项功能至少包含： - `functionId` -
`functionName` - `parentFunctionId` - `moduleId` - `description` -
`requirementIds` - `functionType` - `dependencies`

`module-design` 中每个模块至少包含： - `moduleId` - `moduleName` -
`responsibility` - `functionIds` - `dependencies` - `input` - `output`

`traceability-matrix.json` 中每项需求至少包含： - `requirementId` -
`requirementDescription` - `businessScenarioIds` - `moduleIds` -
`functionIds` - `processIds` - `designReferences` - `coverageStatus`

## 8. 统一元数据

`metadata.json`
至少包含套件统一字段：`packageId`、`requirementId`、`taskId`、`designVersion`、`designType`、`skillName`、`skillVersion`、`status`、`artifactPath`、`upstreamVersions`、`contentHash`、`assumptions`、`openIssues`、`validation`、`review`。

其中 `designType` 固定为 `OVERVIEW`，`skillName` 固定为
`design`。状态遵循套件 README。不得将 AI 执行完成自动标记为
`APPROVED`。

## 9. 质量门禁

### BLOCKER

关键需求无对应功能；核心流程不能闭环；核心模块职责不清；关键业务规则缺失；与架构存在重大冲突；设计无法指导详细设计。存在未解决
BLOCKER 不得批准。

### MAJOR

模块职责重叠、重要异常流程缺失、数据关系不清、接口交互不完整、需求追溯有重要遗漏。重大
MAJOR 未解决不得直接批准。

### MINOR

非关键描述、术语、图形和格式问题，记录并按项目规则处理。

报告至少包括需求总数、已覆盖和未覆盖数量、功能模块数量、流程数量、领域对象数量、接口数量、问题统计、整改项和结论。

## 10. 异常与变更

-   需求不清晰：形成待确认问题，不擅自补充规则。
-   业务规则冲突：记录冲突和影响，交由业务责任人确认。
-   架构缺失：允许初步分析，但标记假设；正式批准必须满足上游门禁。
-   现状资料不足：区分已知、推测和待确认内容。
-   发现架构问题：形成变更建议，不擅自修改已批准架构。
-   需求变化：记录新增、删除、修改需求及受影响功能、流程和下游设计。

## 11. 职责边界

本 Skill 不负责： - 系统整体技术架构和部署架构决策（由
`design` 的 `mode=architecture` 负责）。 - Java 类方法、物理数据库表、索引、完整
SQL 和完整 API 字段（由 `design` 的 `mode=detailed` 负责）。 - Word
合并、效能平台回填、附件上传和交付验证（由 `design` 的 `mode=delivery` 负责）。

未经明确授权，不得修改源码、数据库或生产配置。

## 12. 完成时返回

返回需求编号、任务编号、设计版本、需求分析结果、功能和模块清单、流程和领域模型、接口概要、需求覆盖率、假设、待确认事项、质量检查结果、成果路径及当前状态。

**最终原则：概要设计必须把业务需求转化为完整、清晰、可追溯、可实施的功能设计，并为详细设计提供明确依据。**
