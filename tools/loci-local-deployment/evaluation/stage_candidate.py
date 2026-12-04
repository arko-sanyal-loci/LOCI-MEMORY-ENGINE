#!/usr/bin/env python3
"""Download-only, one explicitly audited candidate; no load, evaluation or retry.

Run on the workstation inside a newly created owner-only staging directory.
Progress/status/results are durable there, independent of the calling SSH.
Existing services/config/models are not replaced. A shared lock prevents a
second instance of this worker. Ollama may internally resume network transfers;
this program issues at most one pull request and never retries it.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
import urllib.request

MODEL='qwen3-coder:30b'
MANIFEST='06c1097efce0431c2045fe7b2e5108366e43bee1b4603a7aded8f21689e90bca'
MODEL_BLOB='1194192cf2a187eb02722edcc3f77b11d21f537048ce04b67ccf8ba78863006a'
MODEL_BYTES=18556688736
API='http://127.0.0.1:11435'
REGISTRY='https://registry.ollama.ai/v2/library/qwen3-coder/manifests/30b'

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('redirect prohibited')
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())


def request(url,payload=None,timeout=90):
    data=None if payload is None else json.dumps(payload).encode()
    return OPENER.open(urllib.request.Request(url,data=data,headers={'Content-Type':'application/json'}),timeout=timeout)


def api(path,payload=None):
    with request(API+path,payload,timeout=15) as r:return json.load(r)


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()


def save(root,name,data):
    temporary=root/(name+'.tmp')
    with temporary.open('w') as f:
        json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
    temporary.chmod(0o600);temporary.replace(root/name)


def run(root):
    os.umask(0o077)
    root=root.resolve()
    if root.stat().st_uid!=os.getuid() or root.stat().st_mode & 0o077:raise ValueError('owner-only staging required')
    lock_fd=os.open(root.parent/'candidate-qwen3-coder-30b.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(lock_fd,'w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        save(root,'status.json',{'status':'preflight','pid':os.getpid(),'time':time.time(),'model':MODEL})
        with request(REGISTRY,timeout=20) as response:body=response.read()
        if hashlib.sha256(body).hexdigest()!=MANIFEST:raise ValueError('registry manifest changed; stop')
        manifest=json.loads(body)
        layers=manifest['layers']
        model_layers=[x for x in layers if x['mediaType']=='application/vnd.ollama.image.model']
        if len(model_layers)!=1 or model_layers[0]['digest']!='sha256:'+MODEL_BLOB or model_layers[0]['size']!=MODEL_BYTES:raise ValueError('unexpected model blob')
        save(root,'registry-manifest.json',manifest)
        free=shutil.disk_usage(Path.home()).free
        if free<40*1024**3:raise ValueError('less than 40GiB free disk; stop')
        existing=api('/api/tags')['models']
        matches=[m for m in existing if m['name']==MODEL]
        if matches and (len(matches)!=1 or matches[0]['digest']!=MANIFEST):raise ValueError('existing candidate tag differs; refuse overwrite')
        save(root,'preflight.json',{'time':time.time(),'free_disk_bytes':free,'version':api('/api/version'),'candidate_already_present':bool(matches),'existing_models':[{k:m[k] for k in ('name','digest','size')} for m in existing]})
        if not matches:
            save(root,'status.json',{'status':'downloading','pid':os.getpid(),'time':time.time(),'model':MODEL,'manifest':MANIFEST})
            started=time.monotonic();success=False
            with request(API+'/api/pull',{'model':MODEL,'stream':True},timeout=90) as response, (root/'progress.jsonl').open('a') as progress:
                for raw in response:
                    if time.monotonic()-started>3600:raise TimeoutError('one-hour pull budget exceeded')
                    update=json.loads(raw)
                    progress.write(json.dumps({'time':time.time(),'update':update})+'\n');progress.flush()
                    if 'error' in update:raise ValueError(update['error'])
                    if update.get('status')=='success':success=True
                os.fsync(progress.fileno())
            if not success:raise ValueError('pull ended without success')
        save(root,'status.json',{'status':'verifying','pid':os.getpid(),'time':time.time(),'model':MODEL})
        matches=[m for m in api('/api/tags')['models'] if m['name']==MODEL]
        if len(matches)!=1 or matches[0]['digest']!=MANIFEST:raise ValueError('installed manifest mismatch')
        blob_root=Path.home()/'.local/share/billo-arc/ollama/models/blobs'
        verified=[]
        for layer in layers:
            path=blob_root/layer['digest'].replace(':','-')
            if path.is_symlink() or path.stat().st_size!=layer['size'] or digest(path)!=layer['digest'].split(':',1)[1]:raise ValueError('installed layer hash/size mismatch')
            verified.append({'mediaType':layer['mediaType'],'sha256':layer['digest'],'bytes':layer['size']})
        show=api('/api/show',{'model':MODEL})
        details=show.get('details',{})
        if details.get('quantization_level')!='Q4_K_M' or details.get('family')!='qwen3moe':raise ValueError('model architecture/quantization mismatch')
        license_layers=[x for x in layers if x['mediaType']=='application/vnd.ollama.image.license']
        if len(license_layers)!=1:raise ValueError('license missing')
        license_text=(blob_root/license_layers[0]['digest'].replace(':','-')).read_text()
        if 'Apache License' not in license_text or 'Version 2.0' not in license_text:raise ValueError('license mismatch')
        result={'status':'completed','time':time.time(),'model':MODEL,'manifest':MANIFEST,'verified_layers':verified,'details':details,'license':'Apache-2.0','loaded_by_this_worker':False,'evaluation_started':False,'production_enabled':False,'existing_models_preserved':all(any(n['name']==m['name'] and n['digest']==m['digest'] for n in api('/api/tags')['models']) for m in existing)}
        save(root,'result.json',result);save(root,'status.json',result)


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    try:run(root)
    except Exception as exc:
        save(root,'result.json',{'status':'failed','time':time.time(),'error':type(exc).__name__+': '+str(exc),'retry_attempted':False})
        save(root,'status.json',{'status':'failed','time':time.time(),'error':type(exc).__name__+': '+str(exc),'retry_attempted':False})
        raise
