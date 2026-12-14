# 需求附件与富文本图片取证

由 **Dev Hub intake** 第 2 步使用。读取需求详情后同时检查 `files[]` 附件列表及 `description`、`design_note` 中的 `<img` 标签；任一非空即执行下方对应脚本核对当次清单（脚本自带本机已核验档案复用），不得跳过脚本直接读取历史运行目录中的旧截图或旧附件。

- 先执行 `python3 "<aegis-mode 绝对路径>/scripts/download_attachment.py" --story-num "<需求编号>"`。脚本从原始需求回包取得 `files[]` 的附件 ID 和档名，逐项核对本机档案。回报 `reused` 时直接打开回执里的档案。无法调用 dev-cli 时，从原始回包取得 ID 与档名，逐项运行 `download_attachment.py --evidence "<story_num>" "<附件 ID>" "<file_alias>"`。以查核结果判断本机是否有档。
- 本机无经核验的同一附件时，打开 Dev Hub 原始需求单，在「附件（attachment）」分页核对档名，点该档案的「下载（download）」并确认浏览器实际保存的位置。网页下载不可用时，用既有 `dev-cli` 登录态执行 `python3 "<aegis-mode 绝对路径>/scripts/download_attachment.py" --file-path "<file_url>" --output "<目标档案绝对路径>"`。脚本通过 MCP 签发，立即请求签发地址的原主机，遇到 403 重新取址一次。取得档案后，用同一条 `--evidence` 命令加 `--from-file "<下载的档案绝对路径>"` 归档，再打开档案阅读。仅有签发回包时继续按实际取档结果处理。
- 核对 HTTP 下载成功、档案非空且可按预期格式打开后，读取正文、表格和图像。DOCX 有内嵌截图时逐张查看。
- 有富文本图片时，即使只有一张，也执行 `python3 "<aegis-mode 绝对路径>/scripts/extract_story_images.py" --story-num "<需求编号>" --save`。脚本自行读取 Dev Hub 原始回包、提取 `description` 和 `design_note` 的图片，并复用或按完整原址下载，避免转抄网址。只有工具能原样传递单笔 `get_story_info` JSON 记录时，才改用标准输入交给脚本；否则从已登入的原始需求页打开图片。根据回执逐张打开、查看实际内容，再将图中证据写入需求。附件 MCP 用于 `files[].file_url`。
- 退出码 2 时先保留成功的档案和回执。对 `failed` 或 `browser_required`，用同一命令重新查询并读取一次，仍有缺口就在已登入的原始需求页按字段与顺序打开图片。浏览器取到原图后，用同一条 `--save` 命令加 `--from-image "<字段>" "<顺序>" "<原图绝对路径>"` 验证并归档。若图片没有可比对的资源属性，仍保留原图和来源位置。退出码 1 时修正输入或本机储存后重跑。诊断只保存必要的 HTTP 状态、回应类型和大小，Cookie 或签名网址仅用于当次请求。
- 将附件与图片支持的业务结论及附件名称／ID 或富文本字段与图片顺序写入 `requirements.md` 第 2 章。来源有出入时，写明各自支持的结论和仍待确认的问题。取址接口、重试与 HTTP 错误属于执行诊断，需求文档只保留实际内容与尚未补齐的证据；下载地址与签名参数仅供当次请求使用。
