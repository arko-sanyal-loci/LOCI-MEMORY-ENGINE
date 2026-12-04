"""Recover exact public source blobs into local benchmark fixtures; no weights."""
import argparse,hashlib,json,pathlib,subprocess
p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=pathlib.Path);p.add_argument('--fetch',action='store_true');a=p.parse_args()
root=pathlib.Path(__file__).resolve().parent
manifest=json.loads((root/'source-manifest.json').read_text())
if a.fetch:
 for rev in sorted({x['commit'] for x in manifest.values()}):
  subprocess.run(['git','-C',str(a.repo),'fetch','https://github.com/arko-sanyal-loci/LOCI-MEMORY-ENGINE.git',rev],check=True)
for name,meta in manifest.items():
 source='loci_engine/'+name if name.endswith('.py') else 'research/fear_and_absence/fear_and_absence_harness.py'
 data=subprocess.check_output(['git','-C',str(a.repo),'show',meta['commit']+':'+source])
 if hashlib.sha256(data).hexdigest()!=meta['sha256']:raise RuntimeError('pinned source hash mismatch')
 target=root/'sources'/('loci/'+name if name.endswith('.py') else name+'.py');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
print('Verified six pinned public source files; no model calls performed.')
