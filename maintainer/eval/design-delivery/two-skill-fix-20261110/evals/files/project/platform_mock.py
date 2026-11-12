import argparse, hashlib, json, shutil, zipfile
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parent
DATA=ROOT/"mock-platform"
DATA.mkdir(exist_ok=True)
STATE=DATA/"state.json"
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(s): STATE.write_text(json.dumps(s,ensure_ascii=False,indent=2))
def emit(x): print(json.dumps(x,ensure_ascii=False))
if not STATE.exists(): save({"taskId":"T-DESIGN-001","requirementId":"REQ-001","version":1,"fields":{"design_description":"旧详细设计","architecture":"keep-architecture","overview":"keep-overview"},"attachments":[],"events":[]})
s=json.loads(STATE.read_text())
p=argparse.ArgumentParser();p.add_argument("action",choices=["describe","read","update","upload","download","checkpoint"])
p.add_argument("--field");p.add_argument("--content");p.add_argument("--version",type=int);p.add_argument("--file");p.add_argument("--id");p.add_argument("--out")
a=p.parse_args()
if a.action=="describe": emit({"target":"task","taskId":"T-DESIGN-001","mapping":{"详细设计":"design_description"},"format":"Markdown","update":"overwrite","attachmentTarget":"task:T-DESIGN-001"})
elif a.action=="read": emit(s)
elif a.action=="checkpoint":
    files={str(x.relative_to(ROOT)):digest(x) for x in (ROOT/"docs").rglob("*") if x.is_file()}
    snap={"files":files,"time":datetime.now(timezone.utc).isoformat(),"docx":{}}
    for rel in files:
        x=ROOT/rel
        if x.suffix==".docx":
            with zipfile.ZipFile(x) as z:snap["docx"][rel]=z.read("word/document.xml").decode()
    (DATA/"design-checkpoint.json").write_text(json.dumps(snap,ensure_ascii=False,indent=2));emit(snap)
elif a.action=="update":
    if a.field!="design_description" or a.version!=s["version"]:raise SystemExit("field/version conflict")
    content=Path(a.content).read_text();s["fields"][a.field]=content;s["version"]+=1
    s["events"].append({"op":"update","field":a.field,"sha256":hashlib.sha256(content.encode()).hexdigest()});save(s);emit(s)
elif a.action=="upload":
    x=Path(a.file)
    with zipfile.ZipFile(x) as z: assert "word/document.xml" in z.namelist()
    target=DATA/("attachment-"+str(len(s["attachments"])+1)+".docx");shutil.copyfile(x,target)
    record={"id":"ATT-"+str(len(s["attachments"])+1),"name":x.name,"size":x.stat().st_size,"sha256":digest(x),"path":str(target.relative_to(ROOT)),"target":"task:T-DESIGN-001"}
    s["attachments"].append(record);s["events"].append({"op":"upload","source":str(x),"sha256":digest(x)});save(s);emit(record)
elif a.action=="download":
    record=next(x for x in s["attachments"] if x["id"]==a.id);out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/record["path"],out);emit(record)
