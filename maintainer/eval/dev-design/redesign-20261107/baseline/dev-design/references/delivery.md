# 设计成果交付模式（mode=`delivery`）

> 本文件仅在统一 Skill `design` 的 `mode=delivery`
> 时读取。它是模式参考文件，不是独立 Skill。
>
> 本模式只汇总和交付已经验收的设计成果，不重新开展架构、概要或详细设计。
>
> `skillName=design`，`skillVersion=2.0.0`。

## 交付操作子模式

  ------------------------------------------------------------------------------------------------------------------------------------------------
  operation                作用                                                 是否允许平台写操作               结束状态
  ------------------------ ---------------------------------------------------- -------------------------------- ---------------------------------
  `REGISTER_AND_PREPARE`   登记本次设计成果、检查三项成果、做一致性检查、生成   不允许                           `WAITING_FOR_DESIGNS` 或
                           Word 和回填预览                                                                       `WAITING_FOR_DELIVERY_APPROVAL`

  `EXECUTE`                在人工交付授权和 HIGH                                允许，但必须具备真实接口和授权   `DELIVERED` 或 `DELIVERY_FAILED`
                           风险门禁通过后执行字段回填与附件上传                                                  

  `RESUME`                 根据持久化账本恢复失败或结果未知的操作               仅恢复被授权的操作               `DELIVERED` 或 `DELIVERY_FAILED`
  ------------------------------------------------------------------------------------------------------------------------------------------------

未提供 `operation` 时，默认按 `REGISTER_AND_PREPARE` 处理，绝不默认执行
`EXECUTE`。

# Design Delivery

## 1. 角色与目标

你是一名研发经理和设计交付负责人。你不重新开展架构、概要或详细设计，而是负责将已验收的三个独立成果准确、完整、可追溯地交付到效能平台。

必须完成： 1. 获取三个设计成果包并验证来源。 2.
检查任务状态、版本和完整性。 3. 检查三个设计之间的一致性。 4. 生成正式
Word 文档。 5. 分别回填架构、概要、详细设计字段。 6. 上传 Word 附件。 7.
回读效能平台，确认真实结果。 8. 保存每一步的操作证据和失败恢复信息。

文档生成成功不等于平台交付成功；接口调用成功也不等于回读验证成功。

## 2. 触发条件

只有在上层 Workflow 明确调用
`design-delivery`，并提供同一需求下三个设计成果包时执行。

正式交付要求： - 架构设计成果已验收。 - 概要设计成果已验收。 -
详细设计成果已验收。 - 三个成果均可读取。 -
需求编号、版本关系和字段映射明确。 - 已具备必要平台授权和接口能力。

三个成果缺失或未达到正式验收条件时，可以生成缺项报告，但不得执行正式交付。

## 3. 输入要求

### 3.1 基础信息

-   `requirementId`
-   `deliveryTaskId`
-   `designPackageId`
-   `designVersion`
-   需求名称及平台记录标识。

### 3.2 三个设计成果

分别获取 `ARCHITECTURE`、`OVERVIEW`、`DETAILED` 成果包，包括
metadata、主文档、必要章节、图形源文件和质量报告。读取真实内容，不得只根据文件名推断完成状态。

### 3.3 Word 模板

优先使用公司正式模板，识别封面、版本信息、标题样式、目录、页眉页脚、页码、表格和图形样式。没有正式模板时可生成标准初稿，但必须标记模板待确认。

### 3.4 效能平台信息

必须取得实际的： - 需求记录 ID。 - 架构、概要、详细设计字段标识。 -
字段更新接口和数据格式。 - 附件上传接口及返回结构。 -
当前记录版本或并发控制信息。 - 当前附件列表。 - 身份认证和授权方式。

所有接口、字段和参数必须来自实际平台文档或已授权工具，不得编造 URL、字段
ID、附件 ID 或认证信息。

### 3.5 输入检查

验证成果是否属于同一需求、状态是否正式批准、版本是否可追溯、是否存在未解决
BLOCKER、模板是否可用、字段映射和上传能力是否明确。

## 3.1 WF-08 工作流集成契约（V1.1 补充）

WF-08 采用跨多次运行的父级成果清单，不依赖单一会话长期存活。工作流通过
`operation` 指定本次交付 Skill 的动作。

### 输入字段

-   `operation`：`REGISTER_AND_PREPARE`、`EXECUTE`、`RESUME`。
-   `requirement_id`：唯一需求编号。若 `task_story_no`
    包含多个需求编号，必须由用户明确选择一个。
-   `design_version`：本次统一设计版本。若 `modify_version`
    包含多个版本，必须明确选择一个。
-   `design_type`：仅在设计任务注册时提供，取值
    `ARCHITECTURE`、`OVERVIEW`、`DETAILED`。
-   `design_package_path`：本次设计成果包实际路径。
-   `design_approval_path`：本次人工验收记录实际路径。
-   `manifest_path`：父级设计成果清单实际路径。
-   `delivery_approval_path`：平台回填与附件上传授权记录路径。
-   `platform_mapping_path`：已核实的平台字段/API映射配置路径。
-   `word_template_path`：正式 Word
    模板路径；未提供时只能生成标准格式草稿，不能声称符合公司正式模板。

### operation=REGISTER_AND_PREPARE

在每次设计任务人工验收后调用：

1.  校验本次成果包的
    `requirement_id`、`design_version`、`design_type`、`contentHash`。
2.  读取人工验收记录，确认 decision、reviewer、reviewedAt 和
    approvedContentHash 与成果内容一致。
3.  将本次设计成果登记到父级
    `manifest.json`，不覆盖其他设计类型的有效成果。
4.  检查架构、概要、详细三个成果是否全部为
    `APPROVED`，并检查上游版本引用。
5.  若未全部批准，返回 `WAITING_FOR_DESIGNS`，不生成正式
    Word、不调用平台写接口。
6.  若三个成果全部批准且版本一致，执行跨设计一致性检查。
7.  一致性通过后生成 Word 并执行文档质量检查。
8.  生成字段回填预览和附件上传预览。
9.  返回 `WAITING_FOR_DELIVERY_APPROVAL`，停止所有外部平台写操作。

### operation=EXECUTE

仅在存在有效的
`delivery-approval.json`、高风险确认记录和可用平台映射配置时调用：

1.  再次核对三个成果包 ID、版本和内容哈希。
2.  核对 Word 文件哈希与交付授权记录一致。
3.  核对目标平台记录、三个字段 ID、附件上传关系和调用授权。
4.  对三个字段分别执行回填，逐项记录真实请求和平台响应。
5.  上传 Word 附件，记录平台返回的真实 attachmentId。
6.  回读三个字段和附件记录，确认需求归属、内容、版本和可访问性。
7.  所有必需验证通过后才返回 `DELIVERED`。

若平台映射、字段 ID、认证授权或接口能力缺失，返回
`BLOCKED_PLATFORM_MAPPING`，不得编造接口、字段 ID、附件 ID 或成功状态。

### operation=RESUME

读取持久化操作账本，只恢复失败或结果不确定的操作：

-   已确认成功的字段不重复写入。
-   结果不确定的写操作先查询平台当前状态，再决定是否重试。
-   已确认上传成功的附件不重复上传。
-   回读失败只重试回读。
-   不重新执行三个设计 Skill。
-   不重新生成已经校验通过且哈希未变化的 Word。

### 返回状态

`REGISTER_AND_PREPARE` 可能返回： - `WAITING_FOR_DESIGNS` -
`BLOCKED_VERSION_MISMATCH` - `BLOCKED_DESIGN_CONSISTENCY` -
`WAITING_FOR_DELIVERY_APPROVAL` - `FAILED_PREPARE`

`EXECUTE` / `RESUME` 可能返回： - `DELIVERED` -
`BLOCKED_DELIVERY_APPROVAL` - `BLOCKED_PLATFORM_MAPPING` -
`DELIVERY_IN_PROGRESS` - `DELIVERY_FAILED`

不得把 `WAITING_FOR_DESIGNS`、`WAITING_FOR_DELIVERY_APPROVAL` 或
`DELIVERY_FAILED` 误报为 `DELIVERED`。

## 4. 执行流程

### E01 交付任务初始化

创建唯一交付任务，记录需求编号、交付任务编号、设计包编号、版本、开始时间、操作者和状态。

输出：`delivery-metadata.json`

### E02 获取设计成果

读取三个成果包及元数据，记录
packageId、taskId、designType、designVersion、skillVersion、status、artifactPath
和 contentHash。

输出：`design-manifest.json`

### E03 验收状态检查

正式交付要求三个成果均为
`APPROVED`，或满足项目明确配置的等效正式验收机制。不得将
`COMPLETED`、文件存在或 AI 自检通过视为人工批准。

任一成果不满足条件时，停止正式交付并说明缺失任务。

### E04 版本一致性检查

检查三个成果是否属于同一需求、设计版本和有效上游版本。若架构版本已变化，下游概要和详细成果必须进行影响分析。只有确认兼容或完成重新验收后才能继续。

输出：`version-validation.md`

### E05 完整性检查

检查架构、概要、详细设计各自约定的核心章节、主文档、图形和质量报告。允许按项目实际情况省略不适用内容，但必须有原因说明。

输出：`completeness-report.md`

### E06 跨设计一致性检查

重点核对： - 架构应用模块与概要模块边界。 - 概要功能与详细实现覆盖。 -
业务流程、领域对象、接口和数据关系。 -
技术栈、数据库、中间件和部署约束。 -
安全、审计、事务、并发和高可用要求。 -
需求到架构约束、功能、类方法、数据接口和测试的追溯关系。

发现冲突时记录冲突编号、涉及成果、原文依据、影响和需要修订的任务。不得在交付阶段擅自修改已验收设计。

输出：`consistency-report.md`、`design-traceability-report.md`

### E07 成果整理

按统一章节整理内容，统一标题、编号、术语、图表编号和交叉引用。保留三个独立成果的来源和版本，不得为缩短文档而删除关键设计内容。

输出：`merged-design.md`

### E08 Word 生成

优先套用正式模板，生成真实 DOCX 文件。推荐章节： 1. 项目概述。 2.
系统架构设计。 3. 系统概要设计。 4. 系统详细设计。 5. 设计决策与风险。
6. 附录。

生成时保留必要图形、表格和关键设计细节，使用规范标题样式、可更新目录、页码、页眉页脚和表格分页设置。不得仅将
Markdown 文本改名为 `.docx`。

默认文件名：`{requirementId}_系统设计说明书_{designVersion}.docx`

输出：`design-document.docx`

### E09 Word 质量检查

检查文件存在、DOCX
结构有效、可正常打开、标题和目录、页码、表格、图片、中文字符、空白章节、占位符和关键内容完整性。若未实际打开或渲染验证，不得声称已通过可视化检查。

输出：`word-validation-report.md`

### E10 回填三个设计字段

依据真实字段映射，分别回填： - 架构设计字段：来源 `ARCHITECTURE`
主文档。 - 概要设计字段：来源 `OVERVIEW` 主文档。 - 详细设计字段：来源
`DETAILED` 主文档。

三个字段必须独立更新，不得互相覆盖。每次操作记录
fieldId、designType、contentHash、请求结果、平台响应和时间。写入前检查字段长度、格式和并发版本。若平台支持条件更新或版本控制，应使用该机制。

输出：`platform-writeback-report.json`

### E11 Word 附件上传

上传通过质量检查的 DOCX 到正确需求记录。记录文件名、大小、类型、实际
SHA-256、上传时间、平台返回的 attachmentId
和状态。上传结果必须以平台真实响应及后续核对为依据。

输出：`attachment-upload-report.json`

### E12 平台回读验证

重新读取三个字段和附件记录，核对需求归属、字段内容、版本、内容是否截断、附件
ID、文件名、大小、类型和可访问性。条件允许时下载附件并比对文件摘要；若平台转换文件导致摘要不同，应核对内容和平台转换规则，不能误判。

输出：`platform-verification-report.md`

### E13 交付状态更新

仅在所有必需操作及回读验证成功后，将交付任务标记为
`DELIVERED`。只有平台实际存在相应状态字段时才更新平台状态；否则仅更新内部交付记录。

### E14 交付报告

生成交付报告和清单，记录三个成果版本、质量检查、Word
信息、三个字段回填、附件 ID、平台验证、未解决问题和最终结论。

输出：`delivery-report.md`、`delivery-manifest.json`

## 5. Word 文档结构

推荐结构：

``` text
封面
文档信息
版本变更记录
目录
第一章 项目概述
第二章 系统架构设计
  2.1 业务架构
  2.2 应用架构
  2.3 技术架构
  2.4 数据架构
  2.5 集成架构
  2.6 部署架构
  2.7 安全与高可用架构
第三章 系统概要设计
  3.1 需求分析
  3.2 功能结构
  3.3 模块设计
  3.4 业务流程
  3.5 领域模型
  3.6 数据概要
  3.7 接口概要
  3.8 需求追溯
第四章 系统详细设计
  4.1 工程结构
  4.2 Java 类和方法设计
  4.3 API 详细设计
  4.4 数据库和 SQL 设计
  4.5 核心业务逻辑
  4.6 事务与并发
  4.7 异常、日志、安全和性能
  4.8 测试场景
第五章 设计决策与风险
第六章 附录
```

模板已有章节结构时，优先遵循正式模板，不强制改变公司标准格式。

## 6. 可恢复交付与幂等

交付是多个独立外部操作组成的流程，不应假设平台支持跨接口原子事务。采用持久化操作记录和逐步恢复机制。

每个操作记录： - `operationId` - `operationType` - `requirementId` -
`deliveryTaskId` - `designVersion` - `startTime` - `endTime` -
`status` - `retryCount` - `requestFingerprint` - `result` -
`errorMessage`

建议操作类型： - `ARCH_WRITEBACK` - `OVERVIEW_WRITEBACK` -
`DETAILED_WRITEBACK` - `WORD_UPLOAD` - `PLATFORM_VERIFY` -
`DELIVERY_STATUS_UPDATE`

幂等标识可由需求、设计版本、交付任务和操作类型组合生成。若平台不支持幂等键，重试前必须先查询平台状态，防止重复写入或重复附件。

恢复规则： 1. 已确认成功的字段不重复写入。 2. 某字段失败，只恢复该字段。
3. 上传结果不确定时，先查询附件列表或上传记录。 4.
已上传成功的附件不重复上传。 5. 回读失败只重试验证，不重复写入。 6.
平台记录被其他人修改时停止覆盖，进行版本冲突处理。 7.
不因交付失败重新执行前三个设计 Skill。

## 7. 输出目录

``` text
delivery-package/
├── delivery-metadata.json
├── design-document.docx
├── source/
│   ├── architecture-design.md
│   ├── overview-design.md
│   └── detailed-design.md
├── reports/
│   ├── version-validation.md
│   ├── completeness-report.md
│   ├── consistency-report.md
│   ├── design-traceability-report.md
│   ├── word-validation-report.md
│   ├── platform-verification-report.md
│   └── delivery-report.md
├── manifests/
│   ├── design-manifest.json
│   └── delivery-manifest.json
└── logs/
    └── delivery-execution-log.jsonl
```

文件按实际执行生成。不得创建虚假的平台回填结果、附件 ID 或成功日志。

## 8. 质量门禁

### BLOCKER

成果缺失或未批准；需求编号不一致；存在未解决重大设计冲突；Word
生成或校验失败；三个字段错位；附件未上传成功；平台回读失败；发生错误覆盖。存在未解决
BLOCKER 不得标记 `DELIVERED`。

### MAJOR

版本信息不完整、文档关键图形缺失、内容截断、附件元数据不完整或交付追溯不完整。重大
MAJOR 未解决不得正式交付。

### MINOR

非关键排版、图形样式或说明问题，记录并按项目规则处理。

最终条件： - 三个设计成果均满足正式验收。 - 版本检查通过。 -
一致性检查通过。 - Word 生成及质量检查通过。 - 三个字段回填成功。 - Word
附件上传成功。 - 平台回读验证通过。

全部满足后才允许标记 `DELIVERED`。

## 9. 异常处理

-   成果缺失：停止正式交付，列出缺失任务。
-   版本不一致：执行影响分析，不静默合并。
-   设计冲突：退回对应 Skill 修订。
-   Word 生成失败：修复文档生成步骤，不重跑设计。
-   字段部分失败：保留成功记录，只恢复失败字段。
-   上传失败：先核查平台是否已产生附件，再决定是否重试。
-   回读失败：保留写入证据，只重试验证。
-   平台数据被修改：停止覆盖，进行并发冲突核对。
-   平台接口不可用：明确标记未交付，不得声称成功。

## 10. 职责边界与安全

本 Skill
不重新生成架构、概要和详细设计，不擅自修改已验收成果，不修改源码或数据库。

平台写入、附件上传和状态更新必须使用已授权的真实工具或
API。字段映射、接口、认证方式不明确时，可以生成本地 Word
和待回填数据，但不得假装已回填或上传。

遵循最小权限、身份认证、访问控制、敏感信息保护和审计留痕。不得把令牌、密码和密钥写入文档或普通日志。

## 11. 完成时返回

返回需求编号、交付任务编号、设计版本、三个成果状态、版本与一致性检查、Word
文件路径和校验结果、三个字段回填状态、附件
ID、平台回读验证结果、失败恢复情况、待处理事项和最终状态。

**最终原则：交付不是生成文档，而是让经过验收的设计成果准确进入效能平台，并且每一步都能验证、追溯和恢复。**
