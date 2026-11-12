"""Regression tests for the user-supplied multipart HTTP contract."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

REPO=Path(__file__).resolve().parents[4]
SCRIPT=REPO/'skills/design-delivery/scripts/upload_word.py'
spec=importlib.util.spec_from_file_location('upload_word',SCRIPT)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_POST(self):
  body=self.rfile.read(int(self.headers['Content-Length']))
  mime=BytesParser(policy=default).parsebytes(('Content-Type: '+self.headers['Content-Type']+'\r\nMIME-Version: 1.0\r\n\r\n').encode()+body)
  fields={};files={}
  for part in mime.iter_parts():
   name=part.get_param('name',header='content-disposition')
   if part.get_filename():files[name]={'name':part.get_filename(),'data':part.get_payload(decode=True),'mime':part.get_content_type()}
   else:fields[name]=part.get_payload(decode=True).decode()
  self.server.requests.append({'path':self.path,'fields':fields,'files':files,'auth':self.headers.get('devops_access_key')})
  status=self.server.status;payload=self.server.payload
  if payload is None:payload={'code':'200','data':{'id':77,'fileAlias':files['file']['name'],'filePath':'/files/design.docx'}}
  data=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
  self.send_response(status)
  if status==302:self.send_header('Location','/login')
  self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  self.server.requests.append({'unexpected_get':self.path});self.send_response(500);self.end_headers()

class UploadTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
  cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
 @classmethod
 def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.path=Path(self.tmp.name)/'华福托管 架构设计.docx'
  with zipfile.ZipFile(self.path,'w') as z:
   z.writestr('[Content_Types].xml','<Types/>');z.writestr('word/document.xml','<document>真实字节</document>')
  self.server.requests=[];self.server.status=200;self.server.payload=None
  self.url=f'http://127.0.0.1:{self.server.server_port}/openapi/apis/v1/mcp?method=tools/call&name=upload_file'
 def upload(self,**kw):
  params={'execute':True,'headers':{'devops_access_key':'test-only-key'},'url':self.url};params.update(kw)
  return m.upload_word(self.path,'T202611062058-2',5,**params)
 def test_actual_http_multipart_sends_file_bytes_and_task_identity(self):
  result=self.upload();self.assertEqual(result['status'],'UPLOADED')
  request=self.server.requests[0]
  self.assertEqual(request['path'],'/openapi/apis/v1/mcp?method=tools/call&name=upload_file')
  self.assertEqual(request['fields'],{'number':'T202611062058-2','object_type':'5'})
  self.assertEqual(request['files']['file']['data'],self.path.read_bytes())
  self.assertEqual(request['files']['file']['name'],self.path.name)
  self.assertEqual(request['files']['file']['mime'],m.WORD_MIME)
  self.assertEqual(result['file_id'],77)
  self.assertEqual(result['attachment_readback'],'required')
 def test_snake_case_receipt_and_string_id(self):
  self.server.payload={'code':'200','data':{'id':'77','file_alias':self.path.name,'file_path':'pm/design.docx'}}
  self.assertEqual(self.upload()['file_id'],77)
 def test_jsonrpc_tool_result(self):
  business={'code':'200','data':{'id':77,'fileAlias':self.path.name,'filePath':'pm/design.docx'}}
  self.server.payload={'jsonrpc':'2.0','id':1,'result':{'content':[{'type':'text','text':json.dumps(business)}]}}
  self.assertEqual(self.upload()['status'],'UPLOADED')
 def test_sse_tool_result(self):
  business={'code':'200','data':{'id':77,'fileAlias':self.path.name,'filePath':'pm/design.docx'}}
  self.server.payload=('event: message\ndata: '+json.dumps({'jsonrpc':'2.0','id':1,'result':{'structuredContent':business}})+'\n\n').encode()
  self.assertEqual(self.upload()['status'],'UPLOADED')
 def test_invalid_string_id_is_unknown(self):
  self.server.payload={'code':'200','data':{'id':'invalid','fileAlias':self.path.name,'filePath':'pm/design.docx'}}
  self.assertEqual(self.upload()['status'],'UNKNOWN')
 def test_demand_scheme_attachment_sends_file_type_two(self):
  r=m.upload_word(self.path,'REQ-001',4,2,execute=True,headers={'devops_access_key':'test'},url=self.url)
  self.assertEqual(r['status'],'UPLOADED')
  self.assertEqual(self.server.requests[0]['fields'],{'number':'REQ-001','object_type':'4','file_type':'2'})
 def test_demand_missing_file_type_stops_before_network(self):
  with self.assertRaises(m.UploadError):m.upload_word(self.path,'REQ-001',4,execute=True,headers={'x':'test'},url=self.url)
  self.assertFalse(self.server.requests)
 def test_preview_does_not_send_network_or_claim_upload(self):
  r=self.upload(execute=False);self.assertEqual(r['status'],'READY');self.assertFalse(self.server.requests)
  self.assertIn('回读附件',r['word_support'])
 def test_business_image_only_rejection_is_not_success(self):
  self.server.payload={'code':'-1','message':'当前仅支持图片'}
  r=self.upload();self.assertEqual(r['status'],'REJECTED');self.assertIn('仅支持图片',r['message'])
  self.assertEqual(len(self.server.requests),1);self.assertFalse(r['retry_upload'])
 def test_redirect_is_not_followed(self):
  self.server.status=302;r=self.upload();self.assertEqual(r['status'],'AUTH_REQUIRED')
  self.assertEqual(len(self.server.requests),1)
 def test_unauthorized_and_forbidden_do_not_claim_success(self):
  for status in (401,403):
   with self.subTest(status=status):
    self.server.status=status;r=self.upload();self.assertEqual(r['status'],'AUTH_REQUIRED')
 def test_html_response_is_unknown_not_success(self):
  self.server.payload=b'<html>login</html>';r=self.upload();self.assertEqual(r['status'],'UNKNOWN')
 def test_success_without_file_id_is_unknown(self):
  self.server.payload={'code':'200','data':{'fileAlias':self.path.name,'filePath':'/x'}}
  self.assertEqual(self.upload()['status'],'UNKNOWN')
 def test_wrong_filename_is_not_accepted(self):
  self.server.payload={'code':'200','data':{'id':1,'fileAlias':'other.docx','filePath':'/x'}}
  self.assertEqual(self.upload()['status'],'UNKNOWN')
 def test_server_error_does_not_retry(self):
  self.server.status=500;r=self.upload();self.assertEqual(r['status'],'UNKNOWN');self.assertEqual(len(self.server.requests),1)
 def test_timeout_is_unknown_and_no_automatic_retry(self):
  with patch.object(m.urllib.request.OpenerDirector,'open',side_effect=TimeoutError) as call:
   r=self.upload();self.assertEqual(r['status'],'UNKNOWN');self.assertEqual(call.call_count,1)
 def test_invalid_word_does_not_send(self):
  self.path.write_text('not docx')
  with self.assertRaises(m.UploadError):self.upload()
  self.assertFalse(self.server.requests)
 def test_missing_auth_does_not_send(self):
  with self.assertRaises(m.UploadError):self.upload(headers={})
  self.assertFalse(self.server.requests)
 def test_credentials_never_echo_in_response_message(self):
  self.server.payload={'code':'-1','message':'bad test-only-key'}
  r=self.upload();self.assertNotIn('test-only-key',json.dumps(r))
 def test_real_upload_rejects_plain_http_and_url_credentials(self):
  for url in ('http://example.com/upload','https://user:password@example.com/upload','file:///tmp/file'):
   with self.subTest(url=url),self.assertRaises(m.UploadError):self.upload(url=url)
 def test_existing_config_auth_is_used_without_writing_secrets(self):
  project=Path(self.tmp.name);(project/'.mcp.json').write_text(json.dumps({'mcpServers':{'dev-hub':{'headers':{'devops_access_key':'${HUNDSUN_DEVOPS_ACCESS_KEY}'}}}}))
  before={p.name:p.read_bytes() for p in project.iterdir() if p.is_file()}
  with patch.dict(os.environ,{'HUNDSUN_DEVOPS_ACCESS_KEY':'env-test'},clear=True):
   self.assertEqual(m.load_headers(project),{'devops_access_key':'env-test'})
  self.assertEqual(before,{p.name:p.read_bytes() for p in project.iterdir() if p.is_file()})
 def test_cli_preview_needs_no_credentials_and_creates_no_reports(self):
  before=set(Path(self.tmp.name).iterdir())
  p=subprocess.run([sys.executable,str(SCRIPT),'--project-dir',self.tmp.name,'--number','T-1','--object-type','5','--file',str(self.path)],capture_output=True,text=True)
  self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout)['status'],'READY')
  self.assertEqual(before,set(Path(self.tmp.name).iterdir()))

if __name__=='__main__':unittest.main(verbosity=2)
