import copy
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from route_policy import Request
from route_local import prepare, execute, bounded_process, load_json

class RouteLocalTests(unittest.TestCase):
    def setUp(self):
        self.req=Request('coding',1,200,128,30000,'work')
        self.prompt=b'write a clamp function'
        self.routing={'profiles':[dict(name='coder',model='local:q4',digest='a'*64,lane='intel',tasks=['coding'],complexities=[0,1],privacy=['work','personal'],context_tokens=2048,output_tokens=512,required_vram_mib=8000,minimum_timeout_ms=1000,validated=True)],'hardware':[dict(lane='intel',free_vram_mib=32000)],'cli_model':dict(model='local:q4',sha256='a'*64,relative_path='models/test.gguf')}
        self.runtime=dict(host='test',model='models/test.gguf',binary='bin/llama-cli',lock_directory='locks',artifacts=[dict(relative_path='models/test.gguf',sha256='a'*64),dict(relative_path='bin/llama-cli',sha256='b'*64)])
        self.receipt=dict(lane='intel',scope='work',backend='local-llama.cpp-vulkan',placement_verified=True,completion_verified=True,cloud_requests_by_this_runner=0)
    def test_prepare_bounded(self):
        p=prepare(self.req,self.routing,self.runtime,self.prompt)
        self.assertEqual((p.lane,p.context_tokens,p.output_tokens),('intel',2048,128))
    def test_unsupported_and_budget(self):
        for request in (replace(self.req,task='reasoning'),replace(self.req,privacy='public'),replace(self.req,thinking=True),replace(self.req,input_tokens=20),replace(self.req,output_tokens=513),replace(self.req,timeout_ms=120001)):
            with self.assertRaises(ValueError): prepare(request,self.routing,self.runtime,self.prompt)
    def test_mismatched_bindings(self):
        for key,value in (('model','other:q4'),('sha256','b'*64),('relative_path','models/other.gguf')):
            routing=copy.deepcopy(self.routing); routing['cli_model'][key]=value
            with self.assertRaises(ValueError): prepare(self.req,routing,self.runtime,self.prompt)
    def test_unsafe_runtime(self):
        for key,value in (('model','/tmp/test'),('binary','../bin/cli'),('lock_directory','/tmp/locks')):
            runtime=copy.deepcopy(self.runtime); runtime[key]=value
            with self.assertRaises(ValueError): prepare(self.req,self.routing,runtime,self.prompt)
    def test_pins_required(self):
        for artifacts in ([],self.runtime['artifacts'][:1],self.runtime['artifacts']*2):
            runtime=dict(self.runtime,artifacts=artifacts)
            with self.assertRaises(ValueError): prepare(self.req,self.routing,runtime,self.prompt)
        runtime=copy.deepcopy(self.runtime); runtime['artifacts'][0]['sha256']='c'*64
        with self.assertRaises(ValueError): prepare(self.req,self.routing,runtime,self.prompt)
    def test_profile_not_compatible_or_validated(self):
        for key,value in (('validated',False),('context_tokens',4096),('lane','cpu')):
            routing=copy.deepcopy(self.routing); routing['profiles'][0][key]=value
            with self.assertRaises(ValueError): prepare(self.req,routing,self.runtime,self.prompt)
    def test_execute_private_snapshots_and_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); paths=[root/name for name in ('routing','runtime','prompt')]
            paths[0].write_text(json.dumps(self.routing)); paths[1].write_text(json.dumps(self.runtime)); paths[2].write_bytes(self.prompt)
            def fake(command,timeout):
                self.assertEqual(timeout,30)
                self.assertEqual(command[command.index('--scope')+1],'work')
                self.assertEqual(command[command.index('--max-tokens')+1],'128')
                snap=Path(command[command.index('--config')+1])
                self.assertNotEqual(snap,paths[1]); self.assertEqual(snap.stat().st_mode & 0o777,0o600)
                self.assertEqual(json.loads(snap.read_text()),self.runtime)
                return 'untrusted code',json.dumps(self.receipt)
            with patch('route_local.bounded_process',side_effect=fake) as run:
                self.assertEqual(execute(self.req,*paths)[0],'untrusted code')
                self.assertEqual(run.call_count,1)
            for receipt in ('not json',json.dumps(dict(self.receipt,placement_verified=False)),json.dumps(dict(self.receipt,scope='personal')),json.dumps(dict(self.receipt,completion_verified=False))):
                with patch('route_local.bounded_process',return_value=('unsafe',receipt)):
                    with self.assertRaises(ValueError): execute(self.req,*paths)
    def test_process_no_shell(self):
        process=MagicMock(returncode=0); process.communicate.return_value=('text','receipt')
        with patch('route_local.subprocess.Popen',return_value=process) as popen:
            self.assertEqual(bounded_process(['python','helper'],2),('text','receipt'))
            self.assertIs(popen.call_args.kwargs['shell'],False)
            self.assertIs(popen.call_args.kwargs['start_new_session'],True)
            process.communicate.assert_called_once_with(timeout=2)
    def test_timeout_kills_group_no_retry(self):
        process=MagicMock(pid=1234); process.communicate.side_effect=[subprocess.TimeoutExpired('helper',1),('','')]
        with patch('route_local.subprocess.Popen',return_value=process) as popen, patch('route_local.os.killpg') as kill:
            with self.assertRaises(subprocess.TimeoutExpired): bounded_process(['helper'],1)
            self.assertEqual(popen.call_count,1); kill.assert_called_once()
            self.assertEqual(kill.call_args.args[0],1234)
    def test_backend_failure_withheld(self):
        process=MagicMock(returncode=1); process.communicate.return_value=('unsafe','error')
        with patch('route_local.subprocess.Popen',return_value=process):
            with self.assertRaises(ValueError): bounded_process(['helper'],2)
    def test_config_duplicate_and_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'config'; p.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError): load_json(p)
            p.write_text('{}'); link=Path(directory)/'link'; link.symlink_to(p)
            with self.assertRaises(ValueError): load_json(link)

if __name__=='__main__': unittest.main()
