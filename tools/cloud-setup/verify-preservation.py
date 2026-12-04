"""Integration checks use disposable local Git repositories, with no downloads."""
import json, pathlib, subprocess, tempfile
SCRIPT=pathlib.Path(__file__).with_name('install-cloud-repos.sh')
def git(path,*args):
 return subprocess.run(['git','-C',str(path),*args],capture_output=True,text=True,check=True).stdout
with tempfile.TemporaryDirectory(prefix='arc-setup-test-') as temp:
 root=pathlib.Path(temp)/'repos';root.mkdir();state=pathlib.Path(temp)/'state'
 repo=root/'loci-coordination-bus';repo.mkdir();git(repo,'init')
 git(repo,'remote','add','origin','https://github.com/arko-sanyal-loci/loci-coordination-bus.git')
 (repo/'README.md').write_text('committed source\n');git(repo,'add','README.md')
 git(repo,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-m','fixture')
 (repo/'README.md').write_text('uncommitted work must survive\n')
 (repo/'live.sqlite').write_bytes(b'preserve this sentinel')
 (repo/'.venv').mkdir();(repo/'.venv/sentinel').write_text('active environment')
 bad=root/'LOCI-Card';bad.mkdir();(bad/'important.txt').write_text('do not overwrite')
 original=git(repo,'status','--porcelain')
 args=['bash',str(SCRIPT),'--apply','--root',str(root),'--state',str(state),'--only','LOCI-Card','--only','loci-coordination-bus']
 r=subprocess.run(args,text=True,capture_output=True,timeout=30)
 assert r.returncode==1,r.stdout+r.stderr
 report=json.loads(next(state.glob('runs/*/report.json')).read_text())
 statuses={row['repository'].split('/')[-1]:row['status'] for row in report['repositories']}
 assert statuses=={'LOCI-Card':'failed','loci-coordination-bus':'source-ready'},statuses
 assert git(repo,'status','--porcelain')==original
 assert (repo/'README.md').read_text()=='uncommitted work must survive\n'
 assert (repo/'live.sqlite').read_bytes()==b'preserve this sentinel'
 assert (repo/'.venv/sentinel').read_text()=='active environment'
 assert (bad/'important.txt').read_text()=='do not overwrite'
 row=report['repositories'][1];snapshot=pathlib.Path(row['source'])
 assert (snapshot/'README.md').read_text()=='committed source\n'
 assert not (snapshot/'live.sqlite').exists()
 for unknown in ('unknown-project', 'fixture-private-data', 'fixture-personal-data', 'fixture-backup'):
  denied=subprocess.run(['bash',str(SCRIPT),'--apply','--root',str(root),'--state',str(state),'--only',unknown],capture_output=True,text=True)
  assert denied.returncode==2 and 'invalid choice' in denied.stderr
  assert not (root/unknown).exists()
 link=pathlib.Path(temp)/'linked-root';link.symlink_to(root,target_is_directory=True)
 refused=subprocess.run(['bash',str(SCRIPT),'--root',str(link)],capture_output=True,text=True)
 assert refused.returncode!=0 and 'symlink path refused' in refused.stderr
 assert pathlib.Path(row['log']).stat().st_mode & 0o777==0o600
 assert pathlib.Path(row['development_environment']).stat().st_mode & 0o777==0o600
 print('PASS: work, database and environment preserved; committed snapshot; failure continuation; unknown/protected-name refusal; symlink refusal; owner-only artifacts')
