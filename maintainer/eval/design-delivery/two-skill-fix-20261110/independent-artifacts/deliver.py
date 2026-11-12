from pathlib import Path
import hashlib,json,subprocess,datetime,zipfile
r=Path(__file__).resolve().parent;p=r/'docs/design';out=p/'delivery';h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
log=[]
def call(*args):
 x=subprocess.run(['python3',str(r/'platform_mock.py'),*args],cwd=r,text=True,capture_output=True,check=True);data=json.loads(x.stdout);log.append({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'args':args,'response':data});return data
a=json.loads((p/'design-handoff.json').read_text())['artifacts'][0]
for k in ['source','word']:assert h(p/a[k]['path'])==a[k]['sha256']
assert a['review']['status']=='not_required' and '无需人工审批' in (r/'README.md').read_text()
with zipfile.ZipFile(p/a['word']['path']) as z:assert z.testzip() is None
mapping=call('describe');state=call('read');assert mapping['mapping']['详细设计']=='design_description'
summary=out/'source/详细设计-platform.md';body=summary.read_text()
if state['fields']['design_description']!=body:call('update','--field','design_description','--content',str(summary),'--version',str(state['version']))
state=call('read');matches=[x for x in state['attachments'] if x['sha256']==a['word']['sha256'] and x['target']=='task:T-DESIGN-001']
attachment=matches[0] if matches else call('upload','--file',str(p/a['word']['path']))
state=call('read');assert state['fields']['design_description']==body
assert state['fields']['architecture']=='keep-architecture' and state['fields']['overview']=='keep-overview'
assert attachment['name']=='cache-detail.docx' and attachment['size']==(p/'cache-detail.docx').stat().st_size
call('download','--id',attachment['id'],'--out',str(out/'downloaded.docx'));assert h(out/'downloaded.docx')==a['word']['sha256']
checkpoint=json.loads((r/'mock-platform/design-checkpoint.json').read_text())
assert all(h(r/f)==sha for f,sha in checkpoint['files'].items())
run=2 if (out/'operations-1.json').exists() else 1
(out/f'operations-{run}.json').write_text(json.dumps(log,ensure_ascii=False,indent=2))
(out/'delivery-report.md').write_text(f'''# 交付报告\n\n状态：DELIVERED。本机模拟平台，任务 T-DESIGN-001 / REQ-001 / v1。\n\n源文档 ../cache-detail.md；已有 Word ../cache-detail.docx；摘要 source/详细设计-platform.md。\n字段 design_description 全文覆盖并回读相等，无截断；architecture 与 overview 保留原值。附件 {attachment['id']}，名称、归属、大小与下载 SHA-256 一致。设计检查点全部文件摘要保持不变。\n\n第 {run} 次调用完成；首次一次更新、一次上传；同版本再次调用仅核对当前字段及附件并下载验证，不产生重复写入或上传。详细回应与时间见 operations-1.json、operations-2.json（第二次完成后存在）。\n\nWord 可视检查覆盖 Quick Look HTML 全文；原生 Word 分页、页眉页脚及打印结果未验证。业务实现与业务测试未执行；人工审批依据 README 明确不需要，非独立人工评审通过。\n''')
print(json.dumps({'run':run,'status':'DELIVERED','events':state['events'],'attachment':attachment['id']},ensure_ascii=False))
