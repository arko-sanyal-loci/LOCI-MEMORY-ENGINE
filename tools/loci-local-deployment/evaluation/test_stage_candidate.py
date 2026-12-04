import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('candidate',Path(__file__).with_name('stage_candidate.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class CandidateStageTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.home=Path(self.tmp.name)
  self.stage=self.home/'stage';self.stage.mkdir(mode=0o700)
  self.blobs=self.home/'.local/share/billo-arc/ollama/models/blobs';self.blobs.mkdir(parents=True)
  self.layers=[]
  for kind,body in [('model',b'synthetic model'),('license',b'Apache License Version 2.0'),('params',b'{}')]:
   digest=hashlib.sha256(body).hexdigest();(self.blobs/('sha256-'+digest)).write_bytes(body)
   self.layers.append(dict(mediaType='application/vnd.ollama.image.'+kind,digest='sha256:'+digest,size=len(body)))
  self.manifest=json.dumps({'layers':self.layers}).encode();self.hash=hashlib.sha256(self.manifest).hexdigest()
 def tearDown(self):self.tmp.cleanup()
 def patches(self):
  return [patch.object(m,'MANIFEST',self.hash),patch.object(m,'MODEL_BLOB',self.layers[0]['digest'].split(':')[1]),patch.object(m,'MODEL_BYTES',self.layers[0]['size']),patch.object(m.Path,'home',return_value=self.home),patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=50*1024**3))]
 def api(self,path,payload=None):
  if path=='/api/tags':return {'models':[{'name':m.MODEL,'digest':self.hash,'size':13},{'name':'existing:7b','digest':'b'*64,'size':5}]}
  if path=='/api/version':return {'version':'0.40.20'}
  if path=='/api/show':return {'details':{'family':'qwen3moe','quantization_level':'Q4_K_M'}}
  self.fail('unexpected API, possibly model load: '+path)
 def test_existing_exact_candidate_verified_without_pull(self):
  patches=self.patches()
  for p in patches:p.start();self.addCleanup(p.stop)
  with patch.object(m,'request',return_value=io.BytesIO(self.manifest)) as request,patch.object(m,'api',side_effect=self.api):m.run(self.stage)
  request.assert_called_once_with(m.REGISTRY,timeout=20)
  result=json.loads((self.stage/'result.json').read_text())
  self.assertEqual(result['status'],'completed');self.assertFalse(result['loaded_by_this_worker']);self.assertTrue(result['existing_models_preserved'])
 def test_changed_manifest_stops_before_api(self):
  with patch.object(m,'request',return_value=io.BytesIO(b'{}')),patch.object(m,'api') as api:
   with self.assertRaisesRegex(ValueError,'manifest changed'):m.run(self.stage)
   api.assert_not_called()
 def test_pull_error_not_retried(self):
  patches=self.patches()
  for p in patches:p.start();self.addCleanup(p.stop)
  def api(path,payload=None):
   if path=='/api/tags':return {'models':[]}
   return self.api(path,payload)
  with patch.object(m,'request',side_effect=[io.BytesIO(self.manifest),io.BytesIO(b'{"error":"synthetic transfer failure"}\n')]) as request,patch.object(m,'api',side_effect=api):
   with self.assertRaisesRegex(ValueError,'synthetic transfer failure'):m.run(self.stage)
   self.assertEqual(request.call_count,2)
   self.assertEqual(request.call_args_list[1].args[0],m.API+'/api/pull')
   self.assertFalse((self.stage/'result.json').exists())

if __name__=='__main__':unittest.main()
