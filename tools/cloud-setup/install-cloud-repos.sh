#!/usr/bin/env bash
set -euo pipefail
# Paste this entire file into a Cloud setup-script field, or run it with bash.
# Default: show plan. Use --apply to clone missing work repos and install deps.
exec python3 - "$@" <<'PY'
import argparse, datetime, fcntl, hashlib, io, json, os, pathlib, re
import shlex, shutil, signal, subprocess, sys, tarfile, tempfile, tomllib
if sys.version_info < (3, 12):
    raise SystemExit("Cloud setup needs Python 3.12+ (tomllib and safe tar extraction).")

INSTALLER_REVISION = '2026-12-04.public.1'
OWNER = 'arko-sanyal-loci'
REPOS = '''LOCI-MEMORY-ENGINE loci-coordination-bus loci-card-papers LOCI-Card
LOCI-Coordinate-BUS LOCI-CARD-PAPER loci-memory-engine-1 docs arc
loci-evidence-system vision-hearing academic-scheduler'''.split()
# Defense in depth if a future edit expands the public allowlist.
def prohibited_name(name):
    return any(part in name.lower() for part in ('private', 'personal', 'backup'))
if any(prohibited_name(name) for name in REPOS):
    raise SystemExit('protected repository category cannot enter public allowlist')
p = argparse.ArgumentParser(description='Preserving, sequential Cloud repository setup (2026-12-04 inventory).')
p.add_argument('--apply', action='store_true', help='perform installation; default is a plan')
p.add_argument('--root', default='/workspace', help='existing and missing checkout parent')
p.add_argument('--state', default=str(pathlib.Path.home()/'.local/share/arc-cloud-setup'))
p.add_argument('--only', action='append', choices=REPOS, help='repeat to select repositories')
p.add_argument('--python', default='3.12', help='Python version for isolated environments')
p.add_argument('--timeout', type=int, default=1200, help='seconds allowed per install command')
a = p.parse_args()
if not 30 <= a.timeout <= 7200: p.error('--timeout must be 30..7200')
if not re.fullmatch(r'3\.\d+(?:\.\d+)?', a.python): p.error('use a numeric Python 3 version')
root = pathlib.Path(a.root).expanduser().absolute()
state = pathlib.Path(a.state).expanduser().absolute()
selected = a.only or REPOS
os.umask(0o077)

def checked_path(path):
    for parent in (path, *path.parents):
        if parent.is_symlink(): raise RuntimeError(f'symlink path refused: {parent}')
    return path

checked_path(root); checked_path(state)
if state == root or state in root.parents: p.error('--state must not contain the checkout root')
for repo in selected:
    if state == root/repo or root/repo in state.parents: p.error('--state must be outside repository checkouts')
if not a.apply:
    for repo in selected:
        if (root/repo).exists(): action = 'preserve checkout; install committed HEAD in a new isolated snapshot'
        else: action = 'clone default branch, then install in an isolated snapshot'
        print(f'{repo}: {action}')
    print(f'Run with --apply. Reports and environments: {state}/runs/')
    sys.exit(0)
for tool in ('git','uv'):
    if not shutil.which(tool): p.error(f'{tool} is required in the Cloud base environment')
root.mkdir(parents=True, exist_ok=True)
state.mkdir(parents=True, exist_ok=True)
if state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
    p.error('--state must be owner-owned and mode 700; existing permissions were not changed')
lock = (state/'setup.lock').open('a')
try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError: p.error('another setup is running; it has not been interrupted')
(state/'runs').mkdir(exist_ok=True)
run = pathlib.Path(tempfile.mkdtemp(prefix=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ-'), dir=state/'runs'))
report = {'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'root': str(root), 'run': str(run), 'repositories': []}
base_env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1',
                UV_CONCURRENT_BUILDS='1', UV_CONCURRENT_INSTALLS='2', MAKEFLAGS='-j2',
                CMAKE_BUILD_PARALLEL_LEVEL='2', OMP_NUM_THREADS='2', HUSKY='0',
                PIP_DISABLE_PIP_VERSION_CHECK='1')
# No secret bindings are serialized or embedded. Package-manager logs stay owner-only.
# Existing configured Git HTTPS authentication is used; no interactive login.

def command(argv, cwd, log, env=None, capture=False):
    log.write(('COMMAND '+shlex.join(map(str, argv))+'\n').encode()); log.flush()
    proc = subprocess.Popen(list(map(str,argv)), cwd=cwd, env=env or base_env,
                            stdout=subprocess.PIPE if capture else log, stderr=log,
                            start_new_session=True)
    try: output, _ = proc.communicate(timeout=a.timeout)
    except BaseException:
        try: os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        proc.communicate(); raise
    if proc.returncode: raise RuntimeError(f'{argv[0]} failed (exit {proc.returncode}); see owner-only install.log')
    return output

def save_report():
    temp=run/'report.tmp'; temp.write_text(json.dumps(report,indent=2)+'\n'); temp.replace(run/'report.json')

for repo in selected:
    row={'repository':f'{OWNER}/{repo}', 'installer_revision':INSTALLER_REVISION, 'python_request':a.python}; report['repositories'].append(row)
    work=run/repo; work.mkdir(); row['log']=str(work/'install.log')
    print(f'Setting up {repo} ...', flush=True)
    try:
        with (work/'install.log').open('wb') as log:
            checkout=checked_path(root/repo)
            if not checkout.exists():
                # Clone atomically; failed or partial clones stay only in this run.
                staging=work/'clone'
                command(['git','-c','core.hooksPath=/dev/null','clone','--depth=1',
                         f'https://github.com/{OWNER}/{repo}.git',staging],root,log)
                if checkout.exists(): raise RuntimeError('checkout appeared during clone; preserved both copies')
                staging.rename(checkout)
            if not (checkout/'.git').exists(): raise RuntimeError('existing destination is not a Git checkout; preserved')
            origin=command(['git','remote','get-url','origin'],checkout,log,capture=True).decode().strip()
            if origin.rstrip('/') not in (f'https://github.com/{OWNER}/{repo}.git',f'https://github.com/{OWNER}/{repo}',f'git@github.com:{OWNER}/{repo}.git'):
                raise RuntimeError('origin differs from expected repository; preserved')
            sha=command(['git','rev-parse','HEAD'],checkout,log,capture=True).decode().strip()
            if not re.fullmatch('[0-9a-f]{40,64}',sha): raise RuntimeError('invalid Git revision')
            row['commit']=sha
            row['working_tree_dirty']=bool(command(['git','status','--porcelain'],checkout,log,capture=True).strip())
            # Reuse successful setups at the same commit instead of rebuilding on every resume.
            reused = None
            for receipt in sorted((state/'runs').glob('*/report.json'), reverse=True):
                if receipt.parent == run or receipt.is_symlink(): continue
                try:
                    previous = json.loads(receipt.read_text())
                    for old in previous.get('repositories', []):
                        if (old.get('repository') == row['repository'] and old.get('commit') == sha
                            and old.get('installer_revision') == INSTALLER_REVISION
                            and old.get('python_request') == a.python
                            and old.get('status') in ('installed', 'source-ready', 'reused')):
                            source = pathlib.Path(old.get('source', '/missing'))
                            if not source.resolve().is_relative_to((state/'runs').resolve()) or not source.is_dir(): continue
                            if old.get('python') and not pathlib.Path(old['python']).is_file(): continue
                            if 'node' in old.get('installed', []) and not (source/'node_modules').is_dir(): continue
                            reused = old; break
                    if reused: break
                except (ValueError, OSError, TypeError): continue
            if reused:
                current_dirty=row['working_tree_dirty']; current_log=row['log']
                row.update(reused, status='reused', working_tree_dirty=current_dirty, log=current_log)
                row['note']='Reused successful setup for unchanged committed source; no reinstall.'
                save_report(); print(f'{repo}: reused',flush=True); continue
            # Install only committed source; never alter an active checkout or its venv/node_modules.
            snapshot=work/'source'; snapshot.mkdir()
            archive=work/'source.tar'
            command(['git','archive','--format=tar',f'--output={archive}',sha],checkout,log)
            with tarfile.open(archive) as tf: tf.extractall(snapshot,filter='data')
            archive.unlink()
            row['source']=str(snapshot)
            env=dict(base_env,LOCI_DB_PATH=str(work/'data/context.sqlite3'),
                     LOCI_GLASSBOX_PATH=str(work/'data/glassbox.jsonl'),
                     LOCI_AGENT_REGISTRY=str(work/'data/agents.json'),
                     LOCI_FEEDBACK_PATH=str(work/'data/feedback.jsonl'))
            (work/'data').mkdir()
            (work/'development.env').write_text('\n'.join(f'export {k}={shlex.quote(env[k])}' for k in ('LOCI_DB_PATH','LOCI_GLASSBOX_PATH','LOCI_AGENT_REGISTRY','LOCI_FEEDBACK_PATH'))+'\n')
            row['development_environment']=str(work/'development.env')
            pyproject=snapshot/'pyproject.toml'; requirements=snapshot/'requirements.txt'
            installed=[]
            if pyproject.exists() or requirements.exists():
                venv=work/'venv'; env['UV_PROJECT_ENVIRONMENT']=str(venv)
                env['VIRTUAL_ENV']=str(venv)
                if (snapshot/'uv.lock').exists():
                    command(['uv','sync','--frozen','--all-extras','--python',a.python],snapshot,log,env)
                else:
                    command(['uv','venv','--python',a.python,venv],snapshot,log,env)
                    install=['uv','pip','install','--python',venv/'bin/python']
                    if pyproject.exists():
                        project=tomllib.loads(pyproject.read_text())
                        if not project.get('build-system'):
                            raise RuntimeError('pyproject without a build system or uv.lock requires a repository recipe')
                        extras=project.get('project',{}).get('optional-dependencies',{})
                        chosen=[x for x in ('dev','mcp','bridge','docs') if x in extras]
                        target='.'+('['+','.join(chosen)+']' if chosen else '')
                        install+=['-e',target]
                    else: install+=['-r','requirements.txt']
                    command(install,snapshot,log,env)
                command(['uv','pip','check','--python',venv/'bin/python'],snapshot,log,env)
                resolved=command(['uv','pip','freeze','--python',venv/'bin/python'],snapshot,log,env,capture=True)
                (work/'resolved-requirements.txt').write_bytes(resolved)
                row['python']=str(venv/'bin/python'); installed.append('python')
            if (snapshot/'package.json').exists():
                package=json.loads((snapshot/'package.json').read_text())
                if not (snapshot/'package-lock.json').exists():
                    raise RuntimeError('Node project needs its declared package-manager/lockfile recipe')
                if not shutil.which('npm'): raise RuntimeError('npm is required for Node project setup')
                engines=package.get('engines',{}).get('node','')
                node_major=command(['node','-p','process.versions.node.split(".")[0]'],snapshot,log,capture=True).decode().strip()
                if repo=='docs' and node_major!='26':
                    toolchain=work/'node-toolchain'; toolchain.mkdir()
                    command(['npm','install','--prefix',toolchain,'--no-audit','--no-fund','node@26','npm@11'],snapshot,log,env)
                    env['PATH']=str(toolchain/'node_modules/.bin')+os.pathsep+env['PATH']
                    row['node_path']=str(toolchain/'node_modules/.bin')
                env['npm_config_engine_strict']='true'
                command(['npm','ci','--no-audit','--no-fund'],snapshot,log,env)
                row['node_engine']=engines; installed.append('node')
            row['status']='installed' if installed else 'source-ready'
            row['installed']=installed
            if not installed: row['note']='No supported root dependency manifest; inspect README for any custom build recipe.'
            row['limitations']='Setup only: no application tests, GPU/model installation, service activation, live DB migration, deployment, or Git push.'
    except (Exception, KeyboardInterrupt) as exc:
        row.update(status='failed',reason=str(exc))
        if isinstance(exc, KeyboardInterrupt): save_report(); raise
    save_report(); print(f'{repo}: {row["status"]}',flush=True)
print(f'Report: {run}/report.json')
failed=[r['repository'] for r in report['repositories'] if r['status']=='failed']
print(f'{len(report["repositories"])} repositories accounted for; {len(failed)} failed; private exclusions retained.')
sys.exit(1 if failed else 0)
PY
