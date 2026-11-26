#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""external-api-doc 生成器：读 spec.json，产出对外接口文档 docx。

零第三方依赖，仅用标准库 zipfile + 手写 OOXML。
用法：python3 gen_api_doc.py <spec.json> <out.docx>
"""
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

W_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R_NS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'

# 页面：A4，页边距 1 英寸。内容宽度 = 11906 - 1440*2
PAGE_W, PAGE_H, MARGIN = 11906, 16838, 1440
CW = PAGE_W - MARGIN * 2

FONTS = {
    "body": '<w:rFonts w:ascii="Times New Roman" w:eastAsia="宋体" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>',
    "head": '<w:rFonts w:ascii="Arial" w:eastAsia="黑体" w:hAnsi="Arial" w:cs="Arial"/>',
    "mono": '<w:rFonts w:ascii="Consolas" w:eastAsia="宋体" w:hAnsi="Consolas" w:cs="Consolas"/>',
}
HEAD_FILL = "D9E2F3"


def esc(text):
    return escape(str(text))


def run(text, font="body", sz=21, bold=False):
    """一个文本 run。sz 单位为半磅，21 = 10.5pt（五号）。"""
    rpr = "<w:rPr>" + FONTS[font]
    if bold:
        rpr += "<w:b/><w:bCs/>"
    rpr += '<w:sz w:val="%d"/><w:szCs w:val="%d"/>' % (sz, sz)
    rpr += "</w:rPr>"
    return '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, esc(text))


def para(inner, style=None, align=None, before=60, after=60, line=320,
         indent=None, outline=None):
    """一个段落。inner 为已拼好的 run 串。"""
    ppr = "<w:pPr>"
    if style:
        ppr += '<w:pStyle w:val="%s"/>' % style
    ppr += ('<w:spacing w:before="%d" w:after="%d" w:line="%d" '
            'w:lineRule="auto"/>' % (before, after, line))
    if indent:
        ppr += '<w:ind w:left="%d"/>' % indent
    if align:
        ppr += '<w:jc w:val="%s"/>' % align
    if outline is not None:
        ppr += '<w:outlineLvl w:val="%d"/>' % outline
    ppr += "</w:pPr>"
    return "<w:p>%s%s</w:p>" % (ppr, inner)


def text_para(text, **kw):
    runs = kw.pop("runs", None)
    if runs is None:
        runs = [run(text)]
    return para("".join(runs), **kw)


def heading(text, level):
    """level 1/2/3，复用文档自带的 HeadingN 样式以便生成目录。"""
    sz = {1: 28, 2: 24, 3: 21}[level]
    return para(run(text, font="head", sz=sz, bold=True),
                style="Heading%d" % level, outline=level - 1,
                before={1: 280, 2: 220, 3: 180}[level],
                after={1: 160, 2: 120, 3: 100}[level])


def page_break():
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def table(rows, widths, header=True, first_col_center=False):
    """rows 为二维列表；单元格内的 \n 会拆成多个段落。widths 单位为 dxa。"""
    total = sum(widths)
    out = ['<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/>' % total]
    out.append("<w:tblBorders>")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        out.append('<w:%s w:val="single" w:sz="4" w:space="0" w:color="808080"/>' % side)
    out.append("</w:tblBorders>")
    out.append('<w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="100" '
               'w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/>'
               '<w:right w:w="100" w:type="dxa"/></w:tblCellMar>')
    out.append("</w:tblPr><w:tblGrid>")
    out.extend('<w:gridCol w:w="%d"/>' % w for w in widths)
    out.append("</w:tblGrid>")
    for ri, row in enumerate(rows):
        is_head = header and ri == 0
        out.append("<w:tr>")
        if is_head:
            out.append("<w:trPr><w:tblHeader/></w:trPr>")
        for ci, cell_text in enumerate(row):
            tcpr = '<w:tcPr><w:tcW w:w="%d" w:type="dxa"/>' % widths[ci]
            if is_head:
                tcpr += '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % HEAD_FILL
            tcpr += '<w:vAlign w:val="center"/></w:tcPr>'
            cell_paras = []
            for line in str(cell_text).split("\n"):
                align = "center" if (first_col_center and ci == 0) else None
                cell_paras.append(para(run(line, sz=20, bold=is_head),
                                       align=align, before=20, after=20, line=280))
            out.append("<w:tc>%s%s</w:tc>" % (tcpr, "".join(cell_paras)))
        out.append("</w:tr>")
    out.append("</w:tbl>")
    # 表格后补一个空段，避免两张表贴在一起
    out.append('<w:p><w:pPr><w:spacing w:before="0" w:after="0"/></w:pPr></w:p>')
    return "".join(out)


def code_block(lines):
    """等宽字体的报文/JSON 块。"""
    return "".join(
        para(run(line if line != "" else " ", font="mono", sz=18),
             before=0, after=0, line=260, indent=360)
        for line in lines
    )


def title_para(text, sz, bold=True, font="head", before=0, after=0):
    return para(run(text, font=font, sz=sz, bold=bold), align="center",
                before=before, after=after)


XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
CT_NS = 'xmlns="http://schemas.openxmlformats.org/package/2006/content-types"'
PKG_REL = 'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"'
DOC_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def content_types():
    return XML_DECL + (
        '<Types %s>'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        '</Types>'
    ) % CT_NS


def root_rels():
    return XML_DECL + (
        '<Relationships %s>'
        '<Relationship Id="rId1" Type="%s/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="%s/extended-properties" Target="docProps/app.xml"/>'
        '</Relationships>'
    ) % (PKG_REL, DOC_REL, DOC_REL)


def document_rels():
    return XML_DECL + (
        '<Relationships %s>'
        '<Relationship Id="rId1" Type="%s/styles" Target="styles.xml"/>'
        '<Relationship Id="rId2" Type="%s/settings" Target="settings.xml"/>'
        '<Relationship Id="rId3" Type="%s/footer" Target="footer1.xml"/>'
        '</Relationships>'
    ) % (PKG_REL, DOC_REL, DOC_REL, DOC_REL)


def settings():
    # updateFields 让 Word 打开时刷新目录域
    return XML_DECL + (
        '<w:settings %s><w:defaultTabStop w:val="420"/>'
        '<w:updateFields w:val="true"/>'
        '<w:compat><w:compatSetting w:name="compatibilityMode" '
        'w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>'
        '</w:settings>'
    ) % W_NS


def _style(sid, name, sz, outline, based="Normal"):
    return (
        '<w:style w:type="paragraph" w:styleId="%s"><w:name w:val="%s"/>'
        '<w:basedOn w:val="%s"/><w:next w:val="Normal"/><w:qFormat/>'
        '<w:pPr><w:keepNext/><w:outlineLvl w:val="%d"/></w:pPr>'
        '<w:rPr>%s<w:b/><w:bCs/><w:sz w:val="%d"/><w:szCs w:val="%d"/></w:rPr>'
        '</w:style>'
    ) % (sid, name, based, outline, FONTS["head"], sz, sz)


def styles():
    return XML_DECL + (
        '<w:styles %s>'
        '<w:docDefaults><w:rPrDefault><w:rPr>%s<w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:rPrDefault>'
        '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="320" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
        '%s%s%s'
        '</w:styles>'
    ) % (W_NS, FONTS["body"],
         _style("Heading1", "heading 1", 28, 0),
         _style("Heading2", "heading 2", 24, 1),
         _style("Heading3", "heading 3", 21, 2))


def footer():
    fld = ('<w:fldSimple w:instr=" PAGE "><w:r><w:rPr>%s'
           '<w:sz w:val="18"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>') % FONTS["body"]
    return XML_DECL + ('<w:ftr %s><w:p><w:pPr><w:jc w:val="center"/></w:pPr>%s</w:p>'
                       '</w:ftr>') % (W_NS, fld)


def core_props(title, author, created):
    return XML_DECL + (
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>%s</dc:title><dc:creator>%s</dc:creator><cp:lastModifiedBy>%s</cp:lastModifiedBy>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified>'
        '</cp:coreProperties>'
    ) % (esc(title), esc(author), esc(author), created, created)


def app_props(title):
    return XML_DECL + (
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        '<Application>external-api-doc</Application><TitlesOfParts><vt:vector '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes" '
        'size="1" baseType="lpstr"><vt:lpstr>%s</vt:lpstr></vt:vector></TitlesOfParts>'
        '</Properties>'
    ) % esc(title)


DEFAULT_WIDTHS = {
    2: [2600, CW - 2600],
    3: [1800, 1800, CW - 3600],
    4: [2200, 1800, CW - 5600, 1600],
    5: [2000, 1600, 1500, 900, CW - 6000],
}


def tbl(spec_table, **kw):
    """spec_table 为 {'rows': [...]} 或 {'rows': [...], 'widths': [...]}。"""
    rows = spec_table["rows"]
    widths = spec_table.get("widths") or DEFAULT_WIDTHS[len(rows[0])]
    return table(rows, widths, **kw)


def build_meta_table(meta):
    rows = [
        ["文档属性", "内容"],
        ["项目/任务名称：", meta.get("project", "")],
        ["项目/任务编号：", meta.get("task_no", "")],
        ["文档名称：", meta.get("doc_name", "")],
        ["文档编号：", meta.get("doc_no", "")],
        ["文档版本号：", meta.get("version", "1.0")],
        ["变更序列号：", meta.get("seq_no", "")],
        ["文档状态：", meta.get("status", "")],
        ["文档编写完成日期：", meta.get("finish_date", "")],
        ["作    者：", meta.get("author", "")],
    ]
    return table(rows, [2600, CW - 2600])


COPYRIGHT = (
    "本文为属于恒生电子股份有限公司所有的机密材料。在获得恒生电子股份有限公司直接的书面允许之前，"
    "本文中的任何部分均不得用各种方法或形式复制或公布于众。这些方法包括电子或机械的方法，如："
    "影印或各种信息储存或重复取用系统。同样，在获得恒生电子股份公司直接的书面允许之前，"
    "本文中的任何部分也不得向第三方披露。"
)


B = chr(92)  # 反斜杠字面量,避免源码转义歧义


def build_cover(spec):
    meta = spec["meta"]
    out = [title_para("恒生电子股份有限公司", 32, before=1200),
           title_para(meta.get("doc_title", meta.get("doc_name", "") + "文档"), 40, before=1600),
           title_para(meta.get("dept", "托管估值产品部"), 24, bold=False, font="body", before=2200),
           title_para("< %s >年 %s 月" % (meta.get("year", ""), meta.get("month", "")),
                      24, bold=False, font="body", before=120),
           page_break()]

    out.append(heading("文档属性", 1))
    out.append(build_meta_table(meta))
    out.append(heading("文档变更历史清单", 1))
    out.append(tbl(spec["history"]))
    out.append(heading("版权说明", 1))
    out.append(text_para(COPYRIGHT))
    out.append(page_break())

    out.append(heading("目录", 1))
    instr = (' TOC ' + B + 'o &quot;1-3&quot; ' + B + 'h ' + B + 'z ' + B + 'u ')
    toc = ('<w:p><w:fldSimple w:instr="%s">'
           '<w:r><w:rPr>%s<w:sz w:val="21"/></w:rPr>'
           '<w:t>按 Ctrl+A 后按 F9 更新域,生成目录</w:t></w:r></w:fldSimple></w:p>') % (instr, FONTS["body"])
    out.append(toc)
    out.append(page_break())
    return "".join(out)


def build_section1(spec):
    out = [heading("1 引言", 1)]
    out.append(heading("1.1 业务背景和需求概述", 2))
    out.extend(text_para(x) for x in spec["background"])
    out.append(heading("1.2 名词解释", 2))
    out.append(tbl(spec["glossary"]))
    out.append(heading("1.3 读者", 2))
    out.extend(text_para(x) for x in spec.get("readers", []))
    return "".join(out)


def build_section2(spec):
    out = [heading("2 方案概述", 1)]
    out.append(heading("2.1 业务流程", 2))
    out.extend(text_para(x) for x in spec["flow"])
    if spec.get("flow_note"):
        out.append(text_para(spec["flow_note"]))
    out.append(heading("2.2 数据字典", 2))
    if spec.get("dictionary_intro"):
        out.append(text_para(spec["dictionary_intro"]))
    out.append(tbl(spec["dictionaries"]))
    out.append(heading("2.3 新增标准数据类型", 2))
    out.append(text_para(spec.get("new_datatypes", "无。")))
    out.append(heading("2.4 新增标准字段", 2))
    out.append(text_para(spec.get("new_fields", "无。")))

    out.append(heading("2.5 业务模型", 2))
    model = spec["model"]
    out.append(text_para(model["intro"]))
    out.append(tbl(model["fields"]))
    if model.get("index_note"):
        out.append(text_para(model["index_note"]))

    out.append(heading("2.6 逻辑设计", 2))
    logic = spec["logic"]
    out.append(heading("2.6.1 处理逻辑", 3))
    out.extend(text_para(x) for x in logic["steps"])
    for x in logic.get("emphasis", []):
        out.append(text_para(None, runs=[run(x, bold=True)]))
    out.append(heading("2.6.2 字段赋值规则", 3))
    out.append(tbl(logic["field_mapping"]))
    out.append(heading("2.6.3 校验规则", 3))
    out.extend(text_para(x) for x in logic.get("validation", []))
    out.append(heading("2.6.4 幂等与重复调用", 3))
    out.extend(text_para(x) for x in logic.get("idempotent", []))
    return "".join(out)


def build_section3(spec):
    api = spec["api"]
    out = [page_break(), heading("3 接口定义", 1)]
    out.append(text_para(None, runs=[run("接口地址：", bold=True), run(api["address"])]))
    out.append(text_para(None, runs=[run("请求方式：", bold=True), run(api["method"])]))
    out.append(text_para(None, runs=[run("报文格式：", bold=True), run(api["content_type"])]))
    out.append(heading("请求 header 额外参数", 3))
    out.append(code_block(api["headers"]))
    out.append(heading("请求 body", 3))
    out.append(code_block(api["request_body"]))
    out.append(heading("响应内容", 3))
    out.append(code_block(api["response_body"]))

    out.append(heading("3.1 入参字段定义", 2))
    out.append(tbl(api["params"]))
    if api.get("sub_params"):
        out.append(text_para(None, runs=[run(api.get("sub_params_title", "子字段定义"),
                                             font="head", bold=True)]))
        out.append(tbl(api["sub_params"]))
    if api.get("params_note"):
        out.append(text_para(api["params_note"], after=60))

    out.append(heading("3.2 出参字段定义", 2))
    out.append(heading("3.2.1 通用字段", 3))
    out.append(tbl(api["common_fields"]))
    out.append(heading("3.2.2 %s 类定义" % api.get("result_class", "Result"), 3))
    out.append(tbl(api["result_fields"]))
    if api.get("response_examples"):
        out.append(heading("3.2.3 返回示例", 3))
        out.append(code_block(api["response_examples"]))
    if api.get("footnote"):
        out.append(text_para(api["footnote"]))
    return "".join(out)


def build_document(spec):
    body = (build_cover(spec) + build_section1(spec)
            + build_section2(spec) + build_section3(spec))
    sect = ('<w:sectPr><w:footerReference w:type="default" r:id="rId3"/>'
            '<w:pgSz w:w="%d" w:h="%d"/>'
            '<w:pgMar w:top="%d" w:right="%d" w:bottom="%d" w:left="%d" '
            'w:header="851" w:footer="992" w:gutter="0"/>'
            '<w:cols w:space="425"/><w:docGrid w:linePitch="312"/></w:sectPr>'
            ) % (PAGE_W, PAGE_H, MARGIN, MARGIN, MARGIN, MARGIN)
    return XML_DECL + ('<w:document %s %s><w:body>%s%s</w:body></w:document>'
                       % (W_NS, R_NS, body, sect))


def write_docx(spec, out_path):
    meta = spec["meta"]
    title = meta.get("doc_title", meta.get("doc_name", "") + "文档")
    parts = {
        "[Content_Types].xml": content_types(),
        "_rels/.rels": root_rels(),
        "docProps/core.xml": core_props(title, meta.get("author", ""),
                                        meta.get("created", "2026-01-01T00:00:00Z")),
        "docProps/app.xml": app_props(title),
        "word/_rels/document.xml.rels": document_rels(),
        "word/document.xml": build_document(spec),
        "word/styles.xml": styles(),
        "word/settings.xml": settings(),
        "word/footer1.xml": footer(),
    }
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".docx", dir=os.path.dirname(os.path.abspath(out_path)))
    os.close(tmp_fd)
    try:
        with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in parts.items():
                z.writestr(name, data.encode("utf-8"))
        shutil.move(tmp_path, out_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def check_docx(path):
    """结构自检：XML 良构、rId 可解析、Content_Types 覆盖全部部件。返回问题列表。"""
    import xml.etree.ElementTree as ET
    problems = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for name in names:
            if name.endswith(".xml") or name.endswith(".rels"):
                try:
                    ET.fromstring(z.read(name))
                except ET.ParseError as exc:
                    problems.append("XML 不良构: %s (%s)" % (name, exc))
        ct = z.read("[Content_Types].xml").decode("utf-8")
        for name in names:
            if name.endswith("/") or name in ("[Content_Types].xml",):
                continue
            if ("PartName=\"/%s\"" % name) in ct or ("Extension=\"%s\"" % name.rsplit(".", 1)[-1]) in ct:
                continue
            problems.append("Content_Types 未覆盖: %s" % name)
        for rels_name, base in (("word/_rels/document.xml.rels", "word/"),
                                ("_rels/.rels", "")):
            if rels_name not in names:
                problems.append("缺少关系文件: %s" % rels_name)
                continue
            root = ET.fromstring(z.read(rels_name))
            for rel in root:
                target = rel.get("Target")
                if rel.get("TargetMode") == "External":
                    continue
                resolved = (base + target).replace("//", "/")
                if resolved not in names:
                    problems.append("%s 指向不存在的部件: %s" % (rels_name, target))
        doc = z.read("word/document.xml").decode("utf-8")
        rel_ids = set(re.findall(r'r:id="([^"]+)"', doc))
        declared = set(re.findall(r'Id="([^"]+)"',
                                  z.read("word/_rels/document.xml.rels").decode("utf-8")))
        for rid in sorted(rel_ids - declared):
            problems.append("document.xml 引用了未声明的 %s" % rid)
    return problems


def main():
    if len(sys.argv) != 3:
        print("usage: gen_api_doc.py <spec.json> <out.docx>", file=sys.stderr)
        return 2
    spec_path, out_path = sys.argv[1], sys.argv[2]
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    missing = [k for k in ("meta", "history", "background", "glossary", "flow",
                           "dictionaries", "model", "logic", "api") if k not in spec]
    if missing:
        print("SPEC_INCOMPLETE: 缺少字段 %s" % ", ".join(missing), file=sys.stderr)
        return 2
    try:
        write_docx(spec, out_path)
    except PermissionError:
        print("DOCX_LOCKED: 目标文件被占用(通常是 Word 已打开),请关闭后重试: %s"
              % out_path, file=sys.stderr)
        return 3
    problems = check_docx(out_path)
    if problems:
        for item in problems:
            print("STRUCTURE_ERROR: %s" % item, file=sys.stderr)
        return 4
    print("written: %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
