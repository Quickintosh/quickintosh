"""Publish the approved, immutable candidate from a protected Actions job."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from release_gate import check

REPO = 'Quickintosh/quickintosh'
SITE = 'Quickintosh/quickintosh.github.io'
REF = 'refs/heads/main'
WORKFLOW = f'{REPO}/.github/workflows/portable.yml@{REF}'


def gh(*args, site=False, body=None):
    env = dict(os.environ)
    token = env.pop('QI_SITE_TOKEN', None)
    if site:
        env['GH_TOKEN'] = token
    return subprocess.check_output(['gh', *args], env=env, input=body)


def api(path, site=False, body=None):
    repo = SITE if site else REPO
    extra = ['-X', 'PUT', '--input', '-'] if body is not None else []
    return json.loads(gh('api', f'repos/{repo}/{path}', *extra, site=site,
                         body=json.dumps(body).encode() if body is not None else None))


def freshness(commit, version, releases):
    if not re.fullmatch(r'\d{4}\.\d{2}\.\d{2}\.[1-9]\d{0,15}', version):
        raise ValueError('Invalid release version')
    if api('commits/main')['sha'] != commit:
        raise ValueError('main advanced during validation')
    if api('immutable-releases')['enabled'] is not True:
        raise ValueError('Enable immutable releases before publishing')
    for item in releases:
        tag = item['tag_name']
        if re.fullmatch(r'\d{4}\.\d{2}\.\d{2}\.\d+', tag):
            if int(tag.split('.')[-1]) >= int(version.split('.')[-1]):
                raise ValueError('Newer or duplicate release already exists')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_packs(directory, components):
    groups = {}
    for item in components:
        name = item['pack']
        if not re.fullmatch(r'runtime-[0-9]{4}\.pack', name):
            raise ValueError('Invalid pack')
        groups.setdefault(name, []).append(item)
    for name, items in groups.items():
        with (directory/name).open('rb') as source:
            for item in sorted(items, key=lambda i: i['offset']):
                if source.tell() != item['offset'] or item['size'] <= 0:
                    raise ValueError('Unexpected pack layout')
                count = item['size']
                h = hashlib.sha256()
                while count:
                    block = source.read(min(count, 1048576))
                    if not block:
                        raise ValueError('Truncated pack')
                    count -= len(block)
                    h.update(block)
                if h.hexdigest() != item['sha256']:
                    raise ValueError('Incorrect component digest')
            if source.read(1):
                raise ValueError('Unreviewed trailing data')


def promote(directory, logs):
    env = os.environ
    if (env.get('GITHUB_ACTIONS') != 'true' or env.get('GITHUB_REPOSITORY') != REPO
            or env.get('GITHUB_REF') != REF or env.get('GITHUB_WORKFLOW_REF') != WORKFLOW
            or env.get('GITHUB_EVENT_NAME') != 'push' or not env.get('QI_SITE_TOKEN')):
        raise ValueError('Requires the main release workflow and site authorization')
    commit = env['GITHUB_SHA']
    manifest = directory/'manifest.json'
    payload = base64.b64decode(json.loads(manifest.read_bytes())['Payload'], validate=True)
    data = json.loads(payload)
    version = data['version']
    if data['sequence'] != int(env['GITHUB_RUN_NUMBER']) or version.split('.')[-1] != env['GITHUB_RUN_NUMBER']:
        raise ValueError('Build number mismatch')
    report = check(payload, json.loads((directory/'license-inventory.json').read_bytes()), logs, commit)
    pages = json.loads(gh('api', '--paginate', '--slurp', 'repos/'+REPO+'/releases?per_page=100'))
    freshness(commit, version, [release for page in pages for release in page])
    with tempfile.TemporaryDirectory() as tmp:
        # Never execute a binary received from another job in this privileged step.
        tool = Path(tmp)/'verify'
        key = env['QI_PUBLIC_KEY']
        if len(base64.b64decode(key, validate=True)) != 32:
            raise ValueError('Invalid pinned key')
        build_env = {k:v for k,v in env.items() if k not in ('GH_TOKEN','QI_SITE_TOKEN','GITHUB_TOKEN')}
        build_env['CGO_ENABLED'] = '0'
        subprocess.run(['go','build','-trimpath','-ldflags','-s -w -X main.publicKey='+key,
                        '-o',tool,'.'], check=True, env=build_env)
        subprocess.run([tool,'verify',manifest], check=True, env=build_env)
        if digest(tool) != digest(directory/'quickintosh-install'):
            raise ValueError('Installer does not match the current source and key')
    installer = (Path(__file__).parent/'install.sh.in').read_text().replace('@VERSION@',version)
    installer = installer.replace('@SHA256@',digest(directory/'quickintosh-install'))
    if installer.encode() != (directory/'install.sh').read_bytes():
        raise ValueError('Unexpected bootstrap')
    expected = {'manifest.json','install.sh','quickintosh-install','license-inventory.json'}
    expected.update(item['pack'] for item in data['components'])
    if {p.name for p in directory.iterdir()} != expected | {'SHA256SUMS'}:
        raise ValueError('Unexpected release files')
    if any(not path.is_file() or path.is_symlink() for path in directory.iterdir()):
        raise ValueError('Unexpected release link')
    verify_packs(directory, data['components'])
    checksums = directory/'SHA256SUMS'
    hashes = {name:digest(directory/name) for name in expected}
    if sorted(checksums.read_text().splitlines()) != sorted(f'{h}  {name}' for name,h in hashes.items()):
        raise ValueError('Invalid release checksums')
    evidence = directory/'validation.json'
    evidence.write_text(json.dumps(report,indent=2)+'\n')
    with checksums.open('a') as out:
        out.write(digest(evidence)+'  validation.json\n')
    sig = directory/'SHA256SUMS.sigstore.json'
    subprocess.run(['cosign','sign-blob','--yes','--bundle',sig,checksums],check=True,env=build_env)
    subprocess.run(['cosign','verify-blob','--bundle',sig,'--certificate-identity',
                    'https://github.com/'+WORKFLOW,'--certificate-oidc-issuer',
                    'https://token.actions.githubusercontent.com',checksums],check=True,env=build_env)
    assets = sorted(directory.iterdir())
    gh('release','create',version,'--repo',REPO,'--draft','--target',commit,
       '--title','Quickintosh '+version,'--notes-file','-',*assets,body=data['notes'].encode())
    draft = json.loads(gh('release','view',version,'--repo',REPO,'--json','apiUrl,isDraft'))
    if not draft['isDraft']:
        raise ValueError('Expected a draft')
    release = api('releases/'+str(int(draft['apiUrl'].split('/')[-1])))
    if (release['target_commitish'] != commit or release['tag_name'] != version
            or {a['name']:a['digest'] for a in release['assets']} != {p.name:'sha256:'+digest(p) for p in assets}):
        raise ValueError('Uploaded assets differ from candidate')
    freshness(commit,version,[r for r in api('releases?per_page=100') if r['id'] != release['id']])
    gh('release','edit',version,'--repo',REPO,'--draft=false','--latest')
    latest = api('releases/latest')
    if latest['id'] != release['id'] or latest['immutable'] is not True:
        raise ValueError('Latest immutable release not confirmed')
    tree = api('git/trees/main', site=True)
    if tree['truncated']:
        raise ValueError('Cannot determine current site revision')
    body = dict(message='Install Quickintosh '+version, branch='main',
                content=base64.b64encode(installer.encode()).decode())
    for entry in tree['tree']:
        if entry['path'] == 'install.sh':
            body['sha'] = entry['sha']
    api('contents/install.sh',site=True,body=body)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('logs',type=Path)
    options = parser.parse_args()
    promote(options.directory.resolve(),options.logs.resolve())
