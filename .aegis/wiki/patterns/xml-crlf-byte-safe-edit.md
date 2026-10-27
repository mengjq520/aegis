# xml-crlf-byte-safe-edit

- 症状: 用常规编辑工具改 .xml 后，`git diff` 显示整个文件被重写（或报 "LF will be replaced by CRLF"），真实改动被淹没，无法评审。
- 根因: 仓库内部分 .xml（如各模块 `deploy/deploy.xml`）是 **UTF-8 + CRLF**；编辑器与字符串替换工具常按 LF 规范化行尾，于是每一行都成为 diff。
- 已验证做法:
  1. 改前取证：`file <path>`（看编码与 CRLF）、统计 `\r\n` 数、确认有无 BOM、确认目标锚点在全文**唯一**。
  2. 用字节级脚本编辑：以 `rb` 读入，以「整行含行尾 `\r\n`」为锚点精确替换，`wb` 写回。
  3. 脚本内置自证断言（四条）：锚点唯一；长度差 == 新增段字节数；`out.replace(新增段, b"") == 原字节`（证明除新增段外**逐字节不变**）；`\r\n` 计数恰好 +N。
  4. 改后复核：`git diff --stat` 应显示 `N insertions(+)` 而非整文件重写；`file` 仍报 CRLF；在**用户明确批准脚本后**才执行。
- 已拒绝做法: 直接用通用 Edit/Write 工具改 CRLF 的 .xml；用 `sed -i` 原地替换；设置环境变量绕过 `xml-write-guard` Hook。Hook 拦截是保护，不是障碍——被拦时应补证据并征求批准，不得暴力绕过。
- 适用条件: 任何 CRLF 或含 BOM 的 XML/pom 文件。本项目 `.claude/hooks/xml-write-guard.sh` 会拦截 .xml 直改，且其提示的项目内 helper 路径在本仓**不存在**，此时须请用户批准字节级脚本。
- 证据: `.aegis/runs/T202609100692-1.md`（结果 `1 file changed, 2 insertions(+)`；CRLF 119→121；BOM 保持无）
- 对应 Skill: `.claude/hooks/xml-write-guard.sh`
