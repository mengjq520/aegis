# Design Skill 模式路由配置

此文件供 Aegis 管理员配置和维护，不是 Skill 运行时首读文件。

  --------------------------------------------------------------------------------------------------------
  用户选择 / mode  统一 Skill     首次读取参考文件               designType       结果目录
  ---------------- -------------- ------------------------------ ---------------- ------------------------
  架构设计 /       `design`       `references/architecture.md`   `ARCHITECTURE`   `architecture-design/`
  `architecture`                                                                  

  概要设计 /       `design`       `references/overview.md`       `OVERVIEW`       `overview-design/`
  `overview`                                                                      

  详细设计 /       `design`       `references/detailed.md`       `DETAILED`       `detailed-design/`
  `detailed`                                                                      

  成果交付 /       `design`       `references/delivery.md`       `DELIVERY`       `delivery/`
  `delivery`                                                                      
  --------------------------------------------------------------------------------------------------------

## 配置原则

1.  效能平台"使用技能"只选择 `design`。
2.  `mode` 是独立输入参数，建议配置为单选下拉框。
3.  `mode` 不由 AI 自动识别；由研发人员明确选择。
4.  Skill 内部根据 `mode`
    读取唯一参考文件，不要求效能平台配置四条条件分支。
5.  `delivery` 模式下再通过 `operation` 区分准备、执行和恢复。
