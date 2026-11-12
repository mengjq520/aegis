# 成果交接方法

在设计文件检查后记录交接资料。`design-delivery` 可直接读取此文件，无需重新建立成果包或交付任务。

在主文档旁写 `design-handoff.json`，采用以下结构。示意值以本次真实资料替换；无关联任务时编号用 `null`。路径相对于交接文件所在目录。

```json
{
  "scope": "single",
  "artifacts": [
    {
      "taskId": null,
      "requirementId": null,
      "designType": "详细设计",
      "version": "本次修订标识",
      "source": {"path": "实际主文档.md", "sha256": "实际文件摘要"},
      "word": {"path": "实际主文档.docx", "sha256": "实际文件摘要"},
      "checks": {"design": "passed", "wordStructure": "passed", "wordVisual": "unverified"},
      "review": {"status": "pending", "evidence": null},
      "openItems": []
    }
  ]
}
```

- `scope`：单份为 `single`；明确要求多份合并交付时为 `combined`，列出所选成果。合订本用顶层 `combinedWord: {path, sha256}` 指向设计阶段已制作的文件，同时保留各来源主文档与版本；各来源没有独立 Word 时，其 `word` 可为 `null`。
- `version`：使用项目版本；无约定时使用可识别的修订时间。分别计算实际文件 SHA-256，不能用版本名称替代摘要。
- `checks`：各项按事实填写 `passed`、`failed`、`unverified` 或 `not_applicable`，将缺失文件、未完成检查及内容阻碍写入 `openItems`。未生成 Word 时 `word` 为 `null`。
- `review`：记录 `approved`、`pending`、`rejected`；项目明确无需人工评审时可用 `not_required` 并注明依据。`evidence` 保存评审记录路径、平台记录引用或用户确认的可追溯位置，并注明其适用的源文档、Word 摘要。合订本评审同时注明所选来源版本与合订本摘要。

先依据已有检查结果写记录，再读回文件确认路径可解析、摘要与当前文件相符。内容尚有阻碍、附件未准备好或评审待完成时，一并返回补齐事项，供设计修订后接续。
