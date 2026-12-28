import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
CHECK = ROOT / "scripts/check_design.py"
REFS = ROOT / "references"
OUTLINE, DETAILED, ARCH = (
    "design-102-outline-template.md",
    "design-103-detailed-template.md",
    "design-106-architecture-template.md",
)


def fill(name):
    """把模板自动填成“定稿”：删填写说明、替换占位符与日期。"""
    text = "\n".join(l for l in (REFS / name).read_text(encoding="utf-8").split("\n") if not l.startswith("> 填写说明"))
    text = re.sub(r"### (\d\.\d\.\d) 【填写：[^】]*】", r"### \1 订单处理流程", text)
    text = text.replace("（模块编号：【填写】）", "（模块编号：M-001）")
    text = re.sub(r"【[^】]*】", "测试内容", text).replace("YYYY-MM-DD", "2026-12-07")
    return text.replace("\n\n\n", "\n\n")


def two_modules(t):
    m = re.search(r"## 2\.1 .*?(?=\n# 3)", t, re.S).group(0)
    return t.replace(m, m + "\n" + m.replace("2.1", "2.2"))


class CheckDesignTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_check(self, text, *extra):
        p = Path(self.tmp.name) / "technical-design.md"
        p.write_text(text, encoding="utf-8")
        r = subprocess.run([sys.executable, str(CHECK), str(p), *extra], capture_output=True, text=True)
        return r.returncode, r.stdout

    def assertFails(self, name, mutate, code=1, sub=None):
        rc, out = self.run_check(mutate(fill(name)))
        self.assertEqual(rc, code, out)
        if sub:
            self.assertIn(sub, out)

    def test_filled_templates_pass(self):
        for n in (OUTLINE, DETAILED, ARCH):
            self.assertEqual(self.run_check(fill(n))[0], 0, n)

    def test_raw_templates_rejected(self):
        for n in (OUTLINE, DETAILED, ARCH):
            self.assertEqual(self.run_check((REFS / n).read_text(encoding="utf-8"))[0], 1, n)

    def test_structure_drift_rejected(self):
        self.assertFails(ARCH, lambda t: re.sub(r"## 7\.3 .*?(?=\n# 8)", "", t, flags=re.S), sub="7.3")
        self.assertFails(ARCH, lambda t: t.replace("## 6.2 技术选型", "## 6.2 技术选择"), sub="6.2")
        self.assertFails(ARCH, lambda t: t.replace("| 序号 | 目标类别 | 目标描述 |", "| 序号 | 类别 | 描述 |"), sub="缺少模板表格")
        self.assertFails(ARCH, lambda t: t.replace("| 1 | 业务目标 | 测试内容 |", "| 1 | 业务目标 |  |"), sub="空单元格")

    def test_document_version_format(self):
        self.assertFails(ARCH, lambda t: t.replace("- 文档版本：V1.0", "- 文档版本：1"), sub="文档版本")

    def test_forbidden_content_rejected(self):
        body = "## 2.2 架构设计范围\n\n测试内容"
        self.assertFails(ARCH, lambda t: t.replace(body, body.replace("测试内容", "[已核实] 见 a.java:1")), sub="已核实")
        self.assertFails(ARCH, lambda t: t.replace(body, body.replace("测试内容", "recovery_manifest")), sub="运行记录")
        self.assertFails(ARCH, lambda t: t.replace("## 2.2 架构设计范围", "## 2.2 架构设计范围\n\n> 填写说明：x"), sub="填写说明")
        self.assertFails(
            DETAILED,
            lambda t: t.replace("| 1 | 测试内容 | 测试内容 |", "| 1 | 需求规格说明书 | .aegis/dev-hub-evidence/S1/requirements.md |"),
            sub="本地运行缓存路径",
        )
        self.assertFails(
            DETAILED,
            lambda t: t.replace("| 1 | 测试内容 | 测试内容 |", "| 1 | 流程产物 | .dev-cli/flows/T1/requirements.md |"),
            sub="本地运行缓存路径",
        )

    def test_not_applicable_rules(self):
        body = "## 2.2 架构设计范围\n\n测试内容"
        self.assertFails(ARCH, lambda t: t.replace(body, body.replace("测试内容", "不涉及：没有")), sub="不得写")
        rc, _ = self.run_check(re.sub(r"(## 8\.4 .*?\n\n)测试内容", r"\1不涉及：本项目无多中心要求", fill(ARCH), flags=re.S))
        self.assertEqual(rc, 0)

    def test_header_rules(self):
        self.assertFails(ARCH, lambda t: t.replace("- 编制日期：2026-12-07", "- 编制日期：2026/12/07"), sub="编制日期")
        self.assertFails(ARCH, lambda t: t.replace("- 项目编号：测试内容\n", ""), sub="项目编号")
        self.assertFails(ARCH, lambda t: t.replace("# 架构设计说明书", "# 其他说明书", 1), code=2)

    def test_type_mismatch(self):
        rc, _ = self.run_check(fill(ARCH), "--type", "102")
        self.assertEqual(rc, 1)

    def test_blocking_question_exit_3(self):
        for tmpl in (OUTLINE, DETAILED, ARCH):
            self.assertFails(
                tmpl,
                lambda t: t.replace("| Q001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |", "| Q001 | 目标分支未建立 | 模块1 | 架构组 | 待确认（阻塞） |"),
                code=3,
            )
        # Status cell carrying extra context alongside 待确认（阻塞） must also exit 3
        self.assertFails(
            DETAILED,
            lambda t: t.replace("| Q001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |", "| Q001 | 目标分支未建 | 模块1 | 架构组 | 待确认（阻塞）：待开分支核实 |"),
            code=3,
        )

    def test_outline_repeatable_sections(self):
        self.assertFails(OUTLINE, lambda t: t.replace("### 4.1.1", "### 4.1.3"), sub="4.1")
        self.assertFails(OUTLINE, lambda t: re.sub(r"### 3\.2\.1.*?(?=\n## 3\.3)", "", t, flags=re.S))
        rc, _ = self.run_check(re.sub(r"## 4\.3 .*?(?=\n# 5)", "## 4.3 状态与流转设计（适用时）\n\n不涉及：无状态流转\n", fill(OUTLINE), flags=re.S))
        self.assertEqual(rc, 0)

    def test_detailed_modules(self):
        self.assertEqual(self.run_check(two_modules(fill(DETAILED)))[0], 0)
        self.assertFails(DETAILED, lambda t: two_modules(t).replace("## 2.2", "## 2.3").replace("### 2.2.", "### 2.3."), sub="连续")
        self.assertFails(DETAILED, lambda t: re.sub(r"### 2\.1\.3 .*?(?=\n### 2\.1\.4)", "", t, flags=re.S), sub="2.1.3")
        self.assertFails(DETAILED, lambda t: re.sub(r"### 2\.1\.9 .*?(?=\n### 2\.1\.10)", "", t, flags=re.S), sub="2.1.9")
        self.assertFails(DETAILED, lambda t: re.sub(r"### 2\.1\.10 .*?(?=\n### 2\.1\.11)", "", t, flags=re.S), sub="2.1.10")
        self.assertFails(DETAILED, lambda t: re.sub(r"### 2\.1\.11 .*?(?=\n# 3)", "", t, flags=re.S), sub="2.1.11")
        self.assertFails(DETAILED, lambda t: t.replace("| 编号 | 待确认事项 | 影响范围 | 责任方 | 状态 |", "| 编号 | 事项 | 范围 | 责任方 | 状态 |"), sub="2.1.11")
        self.assertFails(DETAILED, lambda t: t.replace("| 序号 | 输入名称 | 标识 |", "| 序号 | 名称 | 标识 |"), sub="2.1.3")
        rc, _ = self.run_check(re.sub(r"### 2\.1\.6 .*?(?=\n### 2\.1\.7)", "", fill(DETAILED), flags=re.S))
        self.assertEqual(rc, 0)
        rc, _ = self.run_check(re.sub(r"### 2\.1\.8 .*?(?=\n### 2\.1\.9)", "### 2.1.8 性能（可选）\n\n不涉及：无专门性能要求\n\n", fill(DETAILED), flags=re.S))
        self.assertEqual(rc, 0)

    def test_revision_record_rules(self):
        self.assertFails(ARCH, lambda t: t.replace("- 文档版本：V1.0", "- 文档版本：V1.1"), sub="末行版本")
        row = "| V1.0 | 测试内容 | 初稿 | 测试内容 | 2026-12-07 |"
        self.assertFails(DETAILED, lambda t: t.replace(row, row + "\n" + row), sub="版本号重复")
        self.assertFails(DETAILED, lambda t: t.replace(row, row + "\n\n" + row.replace("V1.0", "V1.1")), sub="空行")
        bumped = fill(DETAILED).replace(row, row + "\n" + row.replace("V1.0", "V1.1")).replace("- 文档版本：V1.0", "- 文档版本：V1.1")
        self.assertEqual(self.run_check(bumped)[0], 0)

    def test_vague_wording_rejected(self):
        body = "## 2.2 架构设计范围\n\n测试内容"
        self.assertFails(ARCH, lambda t: t.replace(body, body.replace("测试内容", "必要时重试")), sub="必要时")
        self.assertFails(ARCH, lambda t: t.replace(body, body.replace("测试内容", "修改相关配置")), sub="相关配置")

    def test_limit_items_required(self):
        self.assertFails(DETAILED, lambda t: re.sub(r"- \*\*存量数据处理：\*\*[^\n]*\n", "", t), sub="存量数据处理")
        self.assertFails(DETAILED, lambda t: re.sub(r"(- \*\*数值精度与舍入：\*\*)[^\n]*", r"\1", t), sub="内容为空")

    def test_cross_references_resolve(self):
        logic = "**功能说明：**\n\n测试内容"
        self.assertFails(DETAILED, lambda t: t.replace(logic, logic.replace("测试内容", "见 §5.2")), sub="§5.2")
        self.assertFails(DETAILED, lambda t: t.replace(logic, logic.replace("测试内容", "失败时返回 E-009")), sub="E-009")
        self.assertFails(DETAILED, lambda t: t.replace(logic, logic.replace("测试内容", "取值见 Q002")), sub="Q002")
        ok = fill(DETAILED).replace("| 1 | 测试内容 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |\n\n## 3.2", "| 1 | E-001 | 测试内容 | 测试内容 | 测试内容 | 测试内容 |\n\n## 3.2")
        ok = ok.replace(logic, logic.replace("测试内容", "失败返回 E-001，见 §3.1，口径见 Q001"))
        self.assertEqual(self.run_check(ok)[0], 0, self.run_check(ok)[1])

    def test_mermaid_braces_not_flagged(self):
        t = fill(ARCH).replace("## 3.3 业务流程架构\n\n测试内容", "## 3.3 业务流程架构\n\n```mermaid\nflowchart TD\n  A{判断} --> B\n```\n\n如图")
        self.assertEqual(self.run_check(t)[0], 0)


if __name__ == "__main__":
    unittest.main()
