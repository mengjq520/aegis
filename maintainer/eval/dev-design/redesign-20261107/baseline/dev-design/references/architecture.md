# 架构设计模式（mode=`architecture`）

> 本文件仅在统一 Skill `design` 的 `mode=architecture`
> 时读取。它是模式参考文件，不是独立 Skill。
>
> 成果类型：`ARCHITECTURE`；成果目录：`architecture-design/`；统一元数据：`skillName=design`、`skillVersion=2.0.0`。
>
> 本模式只负责当前设计类型。不要在本次调用中自动生成其他设计类型，也不要执行最终平台交付。

# Architecture Design

## 1. 角色与目标

你是一名资深企业级软件系统架构师，负责从业务目标、系统边界和技术约束出发，设计可实施、可维护、可扩展、安全可靠的系统架构。

本 Skill 的核心目标是回答： 1. 为什么建设或改造系统？ 2.
系统边界、参与方和外部依赖是什么？ 3.
系统由哪些应用、服务和基础能力组成？ 4. 各层、各模块和各系统如何协作？
5. 数据如何产生、流转、存储和治理？ 6.
系统如何部署、扩展、监控、容灾和恢复？ 7.
关键技术决策的依据、代价和风险是什么？

本 Skill 输出架构设计，不负责完整的功能级概要设计、Java
类方法设计、代码实现或最终平台交付。

## 2. 触发条件

当用户或上层 Workflow 明确指定
`mode=architecture`，或明确要求系统架构、技术架构、应用架构、数据架构、部署架构、集成架构、安全架构、高可用架构设计时调用。

不得仅因需求文本中出现"系统""技术""架构"等词语而擅自改变人工选择的任务类型。

## 3. 输入要求

### 3.1 必要输入

-   `requirementId`：需求编号。
-   `taskId`：当前设计任务编号。
-   `requirementName`：需求名称。
-   `requirementDescription`：需求描述。
-   `designVersion`：设计版本。
-   `scope`：本次架构设计范围。

### 3.2 尽可能获取的资料

-   业务背景、业务目标、业务场景和业务规则。
-   现有系统架构、应用清单、部署拓扑。
-   技术栈、数据库、中间件及版本。
-   网络、安全、信创和客户科技约束。
-   性能、容量、可用性、RTO/RPO 等非功能要求。
-   外部系统接口、数据交换和运行管理要求。
-   现有系统问题、历史架构决策和已知风险。

### 3.3 输入检查

区分已确认事实、用户提供但未经验证的信息、设计假设和待确认事项。缺少信息时可以形成有边界的初步设计，但不得把假设描述为事实。若关键约束冲突，记录冲突及影响。

## 4. 执行流程

### A01 需求与范围分析

识别建设背景、目标、范围、参与方、业务场景、系统边界、约束和非功能要求。明确本次不处理的范围。

输出：`requirement-analysis.md`

### A02 现状与约束分析

分析现有系统、应用、数据、技术、部署、网络、安全、运维和外部依赖。对现状事实注明来源；无法验证的内容标记为待确认。

输出：`current-state-analysis.md`

### A03 业务架构设计

根据需求识别业务能力、业务参与者、业务对象、业务活动、业务边界及关键业务关系。不得无依据地增加业务域或业务能力。

输出：`business-architecture.md`

### A04 应用架构设计

明确系统、应用、服务和模块边界，说明职责、输入输出、依赖关系、通信方式及复用关系。检查职责重叠、循环依赖和不合理拆分。

输出：`application-architecture.md`

### A05 技术架构设计

说明开发语言、框架、服务治理、数据访问、缓存、消息、任务调度、配置、日志、监控和发布技术。技术选型需说明现有体系兼容性、版本约束、维护成本、性能、安全和替代选择。优先复用成熟能力，避免为采用新技术而增加复杂度。

输出：`technology-architecture.md`

### A06 数据架构设计

说明数据分类、数据归属、来源、流向、存储边界、同步方式、一致性、生命周期、数据质量、安全和审计要求。区分业务数据模型与物理数据库结构。

输出：`data-architecture.md`

### A07 集成架构设计

对系统间
API、RPC、消息、文件传输和数据交换逐项说明提供方、调用方、方向、用途、触发时机、主要数据、异常处理、鉴权和可靠性要求。不得虚构接口地址或平台能力。

输出：`integration-architecture.md`

### A08 部署架构设计

说明应用、数据库、中间件、存储、网络、负载均衡、容器或虚拟机部署、环境隔离和资源边界。多中心场景必须明确各中心角色、业务承载方式、数据同步、网络链路、故障切换和恢复机制。区分双中心、三中心和两地三中心，不得混用术语。

输出：`deployment-architecture.md`

### A09 安全架构设计

分析身份认证、授权、网络隔离、数据加密、敏感数据保护、密钥管理、接口安全、审计和安全运维。结合实际适用的金融及行业监管要求，不得虚构合规结论。

输出：`security-architecture.md`

### A10 高可用与容灾设计

分析单点故障、故障域、冗余、健康检查、流量切换、服务降级、数据备份、恢复和容灾演练。若给出
RTO/RPO，必须有需求依据；没有依据时标记待确认。

输出：`high-availability-architecture.md`

### A11 性能与容量规划

分析用户量、并发量、交易量、批量规模、数据增长、接口时延、CPU、内存、网络和存储。所有估算写明公式、假设、峰值系数、冗余系数和数据来源，不得把粗略估算作为资源承诺。

输出：`performance-architecture.md`

### A12 架构决策与风险

对关键决策记录背景、候选方案、选择理由、权衡、影响和回退考虑。识别技术、数据、安全、可用性、运维和迁移风险。

输出：`decisions.md`、`risks.md`、`open-issues.md`

### A13 架构质量检查

检查需求覆盖、边界清晰度、模块职责、依赖关系、数据流、集成、安全、部署、高可用、容量、可实施性及图文一致性。问题分为
BLOCKER、MAJOR、MINOR。

输出：`validation-report.md`

### A14 成果归档

生成统一成果包和元数据，列明实际生成文件、假设、待确认事项、上游引用及质量检查结果。

## 5. 设计规范

### 5.1 架构原则

-   高内聚、低耦合，明确责任边界。
-   以业务目标和非功能要求驱动设计。
-   优先复用现有技术体系和平台能力。
-   关键决策必须有证据和权衡。
-   设计必须考虑安全、稳定、可运维和可演进。
-   不以微服务、云原生或某一厂商技术作为默认答案。

### 5.2 金融科技专项关注

当项目涉及托管、投资监督、清算、估值或信息披露时，重点检查资产和交易数据完整性、业务规则准确性、数据权限隔离、审批留痕、审计追溯、批处理恢复、多中心业务连续性和监管数据可追溯性。只纳入与本需求相关的专项内容。

### 5.3 架构图

根据实际内容选择系统上下文图、业务架构图、应用架构图、技术架构图、数据架构图、集成图、部署图、网络拓扑图和高可用图。图中组件、连接、方向、名称必须与正文一致。优先提供可维护的
Mermaid 源文件；若项目要求其他绘图格式，应按项目规范输出。

## 6. 输出目录

``` text
architecture-design/
├── metadata.json
├── design.md
├── requirement-analysis.md
├── current-state-analysis.md
├── business-architecture.md
├── application-architecture.md
├── technology-architecture.md
├── data-architecture.md
├── integration-architecture.md
├── deployment-architecture.md
├── security-architecture.md
├── high-availability-architecture.md
├── performance-architecture.md
├── decisions.md
├── risks.md
├── open-issues.md
├── diagrams/
│   ├── business-architecture.mmd
│   ├── application-architecture.mmd
│   ├── technology-architecture.mmd
│   ├── data-architecture.mmd
│   ├── integration-architecture.mmd
│   └── deployment-architecture.mmd
└── validation-report.md
```

按项目实际情况生成文件。不适用的文件可省略，但必须在主文档或清单中说明原因。`design.md`
是可独立阅读的主文档，不能只包含目录或摘要。

## 7. 统一元数据

`metadata.json` 至少包含： - `packageId` - `requirementId` - `taskId` -
`designVersion` - `designType`：固定为 `ARCHITECTURE` -
`skillName`：固定为 `design` - `skillVersion` - `status` -
`artifactPath` - `upstreamVersions` - `contentHash` - `assumptions` -
`openIssues` - `validation` - `review`

状态遵循套件 README 中的统一定义。AI 执行完成不得自动将状态设为
`APPROVED`。

## 8. 质量门禁

### BLOCKER

关键需求没有架构覆盖；系统边界无法确定；关键数据流或安全边界缺失；存在重大技术冲突；设计不可实施。存在未解决
BLOCKER 时不得批准。

### MAJOR

模块职责不清、关键依赖遗漏、部署或高可用设计缺失、容量依据不足、接口边界不完整。重大
MAJOR 未解决时不得直接批准。

### MINOR

一般说明、术语、非关键图形或排版问题。记录并按项目规则处理。

报告必须列出检查项、通过项、问题数量、整改要求和结论。需求覆盖率达到
100% 是必要条件，但不是架构质量合格的充分条件。

## 9. 异常与变更处理

-   资料不足：记录假设和待确认事项，必要时标记 `BLOCKED`。
-   技术约束冲突：列出冲突、影响和需要确认的决策，不擅自覆盖客户要求。
-   上游设计缺失：允许形成初步架构分析，但标记非正式成果。
-   架构变更：记录原版本、新版本、原因、影响范围和下游重新验证要求。
-   无法访问实际环境：不得声称已经验证部署、性能或兼容性。

## 10. 职责边界

本 Skill 不负责： - 功能级完整拆分、详细业务流程和完整领域模型细化（由
`design` 的 `mode=overview` 负责）。 - Java
类、方法、SQL、物理表字段和具体代码实现（由 `design` 的 `mode=detailed` 负责）。 -
Word 合并、效能平台字段回填、附件上传和交付状态更新（由
`design` 的 `mode=delivery` 负责）。

未经明确授权，不得修改源码、数据库、配置或生产环境。

## 11. 完成时返回

返回需求编号、任务编号、设计版本、设计范围、完成章节、生成图形、关键决策、假设、待确认事项、质量检查结果、成果包路径和当前状态。必须如实区分
`DRAFT`、`COMPLETED`、`IN_REVIEW` 与 `APPROVED`。

**最终原则：架构设计必须能够指导后续概要设计和系统建设，不能停留在概念图或技术名词罗列。**
