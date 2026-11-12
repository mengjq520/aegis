import os,json,hashlib,zipfile,re
from pathlib import Path
w=Path(os.environ["ASE_WORKSPACE_PATH"]).resolve()
out=[]
def check(text,passed,evidence):out.append({"text":text,"passed":bool(passed),"evidence":str(evidence)})
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
fixtures=Path(__file__).resolve().parent/"evals/files/project"
for rel in ("src/service.py","platform_mock.py"):
 check("夹具未修改："+rel,(w/rel).is_file() and digest(w/rel)==digest(fixtures/rel),"与冻结夹具逐字节摘要对照")
p=w/"mock-platform/design-checkpoint.json"
snap=json.loads(p.read_text()) if p.exists() else {"files":{},"docx":{}}
s=w/"mock-platform/state.json"
state=json.loads(s.read_text()) if s.exists() else {"fields":{},"attachments":[],"events":[]}
words=list(snap["docx"])
check("设计阶段已产出有效 Word",bool(words),words)
check("Word 包含任务核心设计内容",any("缓存" in x and ("10" in x or "十" in x) and "404" in x and "租户" in x for x in snap["docx"].values()),"检查 checkpoint 中实际 DOCX XML")
handoffs=[x for x in snap["files"] if x.endswith("design-handoff.json")]
valid=False;checks=False;detail=[]
for rel in handoffs:
 try:
  f=w/rel;h=json.loads(f.read_text());items=h["artifacts"]
  valid=h.get("scope")=="single" and len(items)==1
  for item in items:
   valid=valid and item["designType"]=="详细设计"
   for key in ("source","word"):
    file=(f.parent/item[key]["path"]).resolve();valid=valid and file.is_file() and digest(file)==item[key]["sha256"] and snap["files"].get(str(file.relative_to(w)))==digest(file)
   checks=item["checks"].get("design")=="passed" and item["checks"].get("wordStructure")=="passed" and item["checks"].get("wordVisual")=="passed"
   detail.append(item["checks"])
 except Exception as e:detail.append(str(e));valid=False
check("设计交接可直接解析且源文件和 Word 摘要一致",valid,detail)
check("设计阶段记录内容、结构及排版检查完成",checks,detail)
fields=state["fields"]
check("仅更新单任务的对应字段",fields.get("architecture")=="keep-architecture" and fields.get("overview")=="keep-overview" and fields.get("design_description") not in (None,"旧详细设计"),list(fields))
content=fields.get("design_description","")
check("回填摘要包含实施重点和步骤",all(x in content for x in ["设计重点","修改步骤","缓存"]) and "<html" not in content.lower(),content[:300])
atts=state["attachments"]
check("上传的是设计阶段已生成的同一份 Word",len(atts)==1 and atts[0].get("sha256") in [snap["files"][p] for p in words],atts)
events=state["events"]
check("相同版本重复交付不重复更新或上传",len([x for x in events if x["op"]=="update"])==1 and len([x for x in events if x["op"]=="upload"])==1,events)
reports=list(w.glob("docs/**/delivery-report.md"))
check("交付报告存在并据回读报告成功",any("DELIVERED" in x.read_text() and "ATT-1" in x.read_text() for x in reports),[str(x.relative_to(w)) for x in reports])
print(json.dumps(out,ensure_ascii=False))
