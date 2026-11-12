# upload_file multipart 修正与实际验收

最终入口为 `https://dev.hundsun.com/openapi/apis/v1/mcp?method=tools/call&name=upload_file`，以 POST multipart/form-data 发送 file 原始字节、number、object_type；需求方案附件另带 file_type=2。该专用路由来自已安装 desktop-client 的 MCP 客户端实现；平台 MCP 手册确认 devops_access_key 认证。网页内部 `/heppm/file/uploadFileAndSaveDb` 使用既有密钥返回 401，不再作为脚本默认入口。Cookie 探测也未取得成功，没有保存凭证。

前版错误：经 CLI 桥接时缺少任务编号与对象类型，并假定需要另行更新附件数组；随后改用网页内部 URL 又发生认证失败。最终改为 MCP 的 multipart 专用路由，直接由 upload_file 保存并关联任务，不额外更新任务附件字段。

## 实际验收

用户已确认 T202611062058 与 T202611062058-2 对应同一任务。本次使用 number=T202611062058-2、object_type=5，仅向正确入口提交一次已有 Word。

- 附件 ID：9942723。
- 文件名：T202611062058-华福托管私募新规抽数问题-架构设计说明书.docx。
- 目标任务 object_id：16664549；object_type：5。
- 实际大小：308250 字节。
- 下载后 SHA-256：6f6712107852a6137b3f403bd97f62e681d06f864d2d5b21373685ebe2b3052e，与本机 Word 一致。
- get_task_info 回读确认附件存在；既有附件 9942720 保留。
- 通过 get_file_download_url 获取链接，在内存下载并核对，未保存签名链接或凭证。

此次上传响应进入 code=200 分支，但脚本对文件回执的严格字段核对返回 UNKNOWN；随即只回读，没有重复上传，最终通过附件归属、文件名、下载字节摘要确认完成。原始上传回执没有留存，无法确定是哪一个字段或类型触发不匹配。解析器现兼容 camelCase/snake_case、正整数字符串 ID、MCP JSON/SSE 包装；这些兼容分支经本机测试验证，未通过重复真实上传验证。最终完成依据是实际平台回读与下载校验。

22 项本机 HTTP 回归通过，涵盖真实 multipart 解析、中文文件名、原始字节、对象参数、响应包装与类型差异，以及拒绝、认证失败、重定向、超时、回执缺项等失败情形。失败和未知状态不自动重试。测试没有替代上述真实验收。

先前页面运行记录包含“No Word generation, no attachments, no follow-up tasks”，可解释该次运行未尝试附件；本轮未修改该配置。Skill 按本次用户要求区分回填、附件上传和完整交付。

接口说明虽写仅支持图片，本次已实测该 MCP 入口接受 DOCX 并完整保存；不推断其他文件类型。运行时仍不新增报告；本目录仅是维护评测证据。
