"""Pull deployment of validated public releases; no incoming port or GitHub token."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

REPOSITORY = 'Raphatc/Sistema_de_gestao_estoque_e-vendas'
ROOT = Path('/home/guilherme/services/greentabacaria')
FILES = {'compose.homelab.yaml', 'backend/target/demo-0.0.1-SNAPSHOT.jar',
         'deploy/Dockerfile.backend', 'deploy/Dockerfile.backend.dockerignore',
         'deploy/Dockerfile.frontend', 'deploy/Dockerfile.frontend.dockerignore',
         'deploy/nginx.conf', 'deploy/verify.py'}


def fetch(url, limit=2_000_000):
    req = urllib.request.Request(url, headers={'User-Agent': 'GreenTab-Deployment/1.0',
                                              'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=90) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Download exceeds allowed size')
    return data


def extract_package(package, destination):
    with tarfile.open(package, 'r:gz') as archive:
        members = archive.getmembers()
        total = 0
        for member in members:
            path = PurePosixPath(member.name)
            name = str(path)
            if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):
                raise ValueError('Unsafe package member')
            if member.isfile() and name not in FILES and not name.startswith('frontend/out/'):
                raise ValueError('Unexpected package file')
            total += member.size
            if total > 400_000_000:
                raise ValueError('Extracted package exceeds allowed size')
        archive.extractall(destination, members=members, filter='data')
    for required in FILES:
        if not (destination / required).is_file():
            raise ValueError('Incomplete deployment package')


def run(*args, **kwargs):
    return subprocess.run(args, check=True, timeout=900, **kwargs)


def compose():
    # Fixed operator-installed configuration; releases cannot expose new ports/mounts.
    run('docker', 'compose', '--ansi', 'never', '--env-file', str(ROOT / 'release.env'),
        '-f', str(ROOT / 'build/compose.homelab.yaml'), 'up', '-d', '--no-deps',
        '--wait', '--wait-timeout', '180', 'backend', 'frontend')


def smoke():
    run('python3', str(ROOT / 'automation/verify.py'), 'http://100.102.45.127:4175',
        str(ROOT / 'secrets/backend.env'))


def deploy(sha, package, work):
    old = {}
    for service in ('backend', 'frontend'):
        old[service] = subprocess.check_output(
            ['docker', 'inspect', '--format', '{{.Image}}', f'greentabacaria-{service}-1'],
            text=True, timeout=30).strip()
        run('docker', 'build', '--label', 'org.opencontainers.image.revision=' + sha,
            '-f', str(work / f'deploy/Dockerfile.{service}'),
            '-t', f'greentab-{service}:{sha}', str(work))
    backups = ROOT / 'backups'
    backups.mkdir(mode=0o700, exist_ok=True)
    with (backups / f'pre-deploy-{int(time.time())}-{sha[:12]}.sql').open('xb') as out:
        run('docker', 'exec', 'greentabacaria-db-1', 'sh', '-c',
            'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump -u"$MYSQL_USER" '
            '--single-transaction --no-tablespaces "$MYSQL_DATABASE"', stdout=out)
    env = ROOT / 'release.env'
    env.write_text('GREENTAB_RELEASE=production\n'
                   'GREENTAB_SECRETS_DIR=/home/guilherme/services/greentabacaria/secrets\n'
                   'GREENTAB_HTTP_PORT=4175\n')
    try:
        for service in old:
            run('docker', 'tag', f'greentab-{service}:{sha}', f'greentab-{service}:production')
        compose()
        smoke()
    except Exception:
        print('Deployment failed; restoring previous application images.', flush=True)
        for service, image in old.items():
            run('docker', 'tag', image, f'greentab-{service}:production')
        # production tags point to the old immutable image IDs. Never roll back DB files.
        compose()
        smoke()
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--retry', action='store_true', help='Retry a previously failed commit')
    args = parser.parse_args()
    os.umask(0o077)
    state = ROOT / 'automation'
    state.mkdir(mode=0o700, exist_ok=True)
    with (state / 'deploy.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('Another deployment is running.')
            return
        api = 'https://api.github.com/repos/' + REPOSITORY
        sha = json.loads(fetch(api + '/commits/main'))['sha']
        if not re.fullmatch('[0-9a-f]{40}', sha):
            raise ValueError('Invalid main revision')
        for marker in ('deployed.sha', 'failed.sha'):
            file = state / marker
            if file.exists() and file.read_text().strip() == sha:
                if marker == 'failed.sha' and args.retry:
                    continue
                print(f'No update: {marker} {sha[:12]}')
                return
        try:
            release = json.loads(fetch(api + '/releases/tags/homelab-' + sha))
        except urllib.error.HTTPError as error:
            if error.code == 404:
                print('Waiting for validated Actions release: ' + sha[:12])
                return
            raise
        if release['draft'] or release['target_commitish'] != sha:
            raise ValueError('Release revision mismatch')
        assets = {item['name']: item for item in release['assets']}
        base = 'https://github.com/' + REPOSITORY + '/releases/download/homelab-' + sha + '/'
        for filename in ('runtime.tar.gz', 'SHA256SUMS'):
            if assets[filename]['browser_download_url'] != base + filename:
                raise ValueError('Unexpected release asset origin')
        checksum = fetch(base + 'SHA256SUMS').decode().strip()
        if not re.fullmatch(r'[0-9a-f]{64}  runtime\.tar\.gz', checksum):
            raise ValueError('Invalid checksum manifest')
        with tempfile.TemporaryDirectory(prefix='release-', dir=state) as directory:
            work = Path(directory)
            package = work / 'runtime.tar.gz'
            package.write_bytes(fetch(base + 'runtime.tar.gz', 200_000_000))
            if hashlib.sha256(package.read_bytes()).hexdigest() != checksum.split()[0]:
                raise ValueError('Package checksum mismatch')
            extract_package(package, work)
            try:
                deploy(sha, package, work)
            except Exception:
                (state / 'failed.sha').write_text(sha + '\n')
                raise
        (state / 'deployed.sha').write_text(sha + '\n')
        print('Deployment verified: ' + sha, flush=True)


if __name__ == '__main__':
    main()
