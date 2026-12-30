#!/usr/bin/env python3
"""Assemble the M1 container on a workstation without a Docker daemon.

Only the pinned, public Docker Official Image is fetched. Layer digests and
uncompressed diff IDs must both match. No registry login, push, Docker socket,
or execution of foreign binaries. Run with --offline once the cache is warm.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(tempfile.gettempdir()) / 'tiiny-expand-oci-0.1'
PORT = '8080/tcp'
VERSION = '0.4.0'
TAG = 'tiiny-expand:' + VERSION
IMAGE = ROOT / 'dist' / f'tiiny-expand-{VERSION}-linux-arm64.tar'
PROOF = ROOT / 'runs' / 'M1' / VERSION / 'image.json'
BASE_URL = 'https://registry-1.docker.io/v2/library/python/'
AUTH = 'https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/python:pull'
CREATED = '2026-12-30T00:00:00Z'
SOURCE = ['LICENSE', 'server.py', 'engine.py', 'learning.py', 'curriculum.py', 'coach.py', 'model_probe.py',
          'web/index.html', 'web/app.css', 'web/learning.css', 'web/app.js', 'web/mark.svg',
          'web/art.js', 'web/sampling.js', 'web/OFL.txt', 'web/dm-sans.woff2']
CT = 'application/vnd.oci.image.'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def encoded(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def as_path(hash_):
    check(re.fullmatch(r'sha256:[0-9a-f]{64}', hash_), 'Invalid digest')
    return 'blobs/sha256/' + hash_[7:]


def read_file(path):
    full = ROOT / path
    check(full.resolve() == full and full.is_file(), f'Missing or unsafe build input: {path}')
    return full.read_bytes()


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        handle.write(data)
    os.replace(handle.name, path)


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, url):
        check(url.startswith('https://'), 'Non-HTTPS registry redirect')
        return super().redirect_request(req, fp, code, msg, headers, url)


class Registry:
    def __init__(self, offline):
        self.opener = urllib.request.build_opener(HttpsOnly)
        self.offline = offline
        self.token = None

    def fetch(self, key, manifest=False):
        cached = CACHE / as_path(key)
        if cached.is_file():
            data = cached.read_bytes()
        else:
            check(not self.offline, f'Not cached: {key}')
            if not self.token:
                with self.opener.open(AUTH, timeout=30) as response:
                    self.token = json.load(response)['token']
            endpoint = ('manifests/' if manifest else 'blobs/') + key
            req = urllib.request.Request(BASE_URL + endpoint)
            # Do not forward the anonymous registry token on a CDN redirect.
            req.add_unredirected_header('Authorization', 'Bearer ' + self.token)
            if manifest:
                req.add_header('Accept', CT + 'manifest.v1+json')
            with self.opener.open(req, timeout=90) as response:
                data = response.read()
            check(digest(data) == key, 'Registry digest mismatch')
            atomic_write(cached, data)
        check(digest(data) == key, f'Corrupt cache: {cached}')
        return data


def fetch_base(offline):
    recipe = read_file('Dockerfile').decode()
    base = re.search(r'^FROM python:[^@\s]+@(sha256:[0-9a-f]{64})$', recipe, re.M)[1]
    registry = Registry(offline)
    manifest = json.loads(registry.fetch(base, manifest=True))
    config = json.loads(registry.fetch(manifest['config']['digest']))
    check((config['os'], config['architecture']) == ('linux', 'arm64'), 'Not ARM64 Linux')
    ids = config['rootfs']['diff_ids']
    check(len(ids) == len(manifest['layers']), 'Invalid layer count')
    layers = []
    for layer, diff_id in zip(manifest['layers'], ids):
        blob = registry.fetch(layer['digest'])
        check(len(blob) == layer['size'], 'Wrong blob size')
        raw = gzip.decompress(blob) if layer['mediaType'].endswith('gzip') else blob
        check(digest(raw) == diff_id, 'Invalid base diff ID')
        layers.append(raw)
    print(f'{base}: verified {len(layers)} layers, platform linux/arm64', flush=True)
    return base, manifest, config, layers


def inspect_runtime(layers):
    """Read ELF identifiers from the image without unpacking or running it."""
    found = {}
    for layer in layers:
        with tarfile.open(fileobj=io.BytesIO(layer), mode='r:') as tar:
            for entry in tar:
                if entry.name == 'usr/local/bin/python3.12':
                    component = 'python'
                elif entry.name.startswith('usr/local/lib/python3.12/lib-dynload/_sqlite3.'):
                    component = 'sqlite3'
                else:
                    continue
                ident = tar.extractfile(entry).read(20)
                check(ident[:6] == b'\x7fELF\x02\x01' and ident[18:20] == b'\xb7\x00',
                      'Expected 64-bit little-endian AArch64 ELF: ' + entry.name)
                found[component] = entry.name
    check(set(found) == {'python', 'sqlite3'}, 'Missing Python or SQLite')
    return found


def tar_bytes(entries):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        for name, value in sorted(entries.items()):
            item = tarfile.TarInfo(name)
            if value is None:
                item.type, item.mode = tarfile.DIRTYPE, 0o755
                if name == 'data':
                    item.uid, item.gid, item.mode = 10001, 10001, 0o700
                archive.addfile(item)
            else:
                item.size, item.mode = len(value), 0o644
                archive.addfile(item, io.BytesIO(value))
    return output.getvalue()


def verify(archive, sources):
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:') as tar:
        def read(path):
            return tar.extractfile(path).read()
        def data(desc):
            result = read(as_path(desc['digest']))
            check(digest(result) == desc['digest'] and len(result) == desc['size'], 'Invalid archive blob')
            return result

        index = json.loads(read('index.json'))
        manifest = json.loads(data(index['manifests'][0]))
        cfg = json.loads(data(manifest['config']))
        [record] = json.loads(read('manifest.json'))
        check(record['RepoTags'] == [TAG], 'Tag mismatch')
        check(record['Config'] == as_path(manifest['config']['digest']), 'Mismatched config')
        ids = cfg['rootfs']['diff_ids']
        check([desc['digest'] for desc in manifest['layers']] == ids, 'Layer chain mismatch')
        check(record['Layers'] == list(map(as_path, ids)), 'Mismatched layer chain')
        for desc in manifest['layers']:
            raw = data(desc)
        with tarfile.open(fileobj=io.BytesIO(raw)) as top:
            check(set(top.getnames()) == {'app', 'app/web', 'data', *('app/' + k for k in sources)}, 'Unexpected files')
            for directory in ('app', 'app/web'):
                item = top.getmember(directory)
                check(item.isdir() and item.mode == 0o755, 'Unreachable directory: ' + directory)
            vol = top.getmember('data')
            check(vol.isdir() and (vol.uid, vol.gid, vol.mode) == (10001, 10001, 0o700), 'Volume permissions')
            for path, expected in sources.items():
                check(top.extractfile('app/' + path).read() == expected, 'Payload mismatch ' + path)
        check(cfg['config']['User'] == '10001:10001' and cfg['config']['Volumes'] == {'/data': {}}, 'Invalid runtime')
        return index['manifests'][0]['digest'], manifest['config']['digest']


def build(base, registry_manifest, config, layers):
    arm_runtime = inspect_runtime(layers)
    files = {f: read_file(f) for f in SOURCE}
    for name, payload in files.items():
        if name.endswith('.py'):
            compile(payload, name, 'exec')
    compose = read_file('compose.yaml').decode()
    check('image: ' + TAG + '\n' in compose, 'Compose tag mismatch')
    dockerfile = read_file('Dockerfile').decode()
    copied = [src for line in dockerfile.splitlines() if line.startswith('COPY --chmod=0644 ')
              for src in line.split()[2:-1]]
    check(sorted(copied) == sorted(SOURCE), 'Docker and offline source lists differ')
    version = re.search(r"""^VERSION\s*=\s*['"]([^'"]+)['"]$""", files['server.py'].decode(), re.M)
    check(version and version[1] == VERSION, 'Server version mismatch')
    probe = json.loads(re.search(r'^HEALTHCHECK .* CMD (\[.+\])$', dockerfile, re.M)[1])
    cmd = json.loads(re.search(r'^CMD (\[.+\])$', dockerfile, re.M)[1])
    check(cmd == ['python3', '-B', 'server.py'] and '/readyz' in probe[-1], 'Check Dockerfile command changes')
    top = tar_bytes({'data': None, 'app': None, 'app/web': None, **{'app/' + k: v for k, v in files.items()}})
    layers.append(top)
    config['created'] = CREATED
    config['rootfs']['diff_ids'].append(digest(top))
    config.setdefault('history', []).append({'created': CREATED, 'created_by': 'tiiny-expand M1 offline package'})
    runtime = config['config']
    runtime.update({
        'User': '10001:10001', 'WorkingDir': '/app', 'Cmd': cmd,
        'ExposedPorts': {PORT: {}}, 'Volumes': {'/data': {}},
        'Healthcheck': {'Test': ['CMD', *probe], 'Timeout': 5_000_000_000,
                        'StartPeriod': 5_000_000_000, 'Retries': 3, 'Interval': 30_000_000_000},
    })
    runtime['Env'].append('PYTHONUNBUFFERED=1')
    check(not runtime.get('Entrypoint'), 'Unexpected entrypoint in base')
    blobs = {}

    def add(payload, media):
        key = digest(payload)
        blobs[as_path(key)] = payload
        return {'mediaType': CT + media, 'digest': key, 'size': len(payload)}

    desc = add(encoded(config), 'config.v1+json')
    layer_descs = [add(layer, 'layer.v1.tar') for layer in layers]
    manifest = {'mediaType': CT + 'manifest.v1+json', 'schemaVersion': 2,
                'config': desc, 'layers': layer_descs}
    main = add(encoded(manifest), 'manifest.v1+json')
    main.update({'platform': {'os': 'linux', 'architecture': 'arm64', 'variant': 'v8'},
                 'annotations': {'io.containerd.image.name': 'docker.io/library/' + TAG,
                                 'org.opencontainers.image.ref.name': VERSION}})
    blobs['index.json'] = encoded({'schemaVersion': 2, 'mediaType': CT + 'index.v1+json', 'manifests': [main]})
    blobs['oci-layout'] = encoded({'imageLayoutVersion': '1.0.0'})
    blobs['manifest.json'] = encoded([{'Config': as_path(desc['digest']), 'RepoTags': [TAG],
                                       'Layers': list(map(as_path, config['rootfs']['diff_ids']))}])
    archive = tar_bytes(blobs)
    image_id, config_id = verify(archive, files)
    atomic_write(IMAGE, archive)
    check(digest(IMAGE.read_bytes()) == digest(archive), 'Disk write failed')
    report = {'image': TAG, 'platform': 'linux/arm64', 'archive': IMAGE.name, 'bytes': len(archive),
              'sha256': digest(archive), 'manifest': image_id, 'config': config_id,
              'upstream_manifest': base, 'upstream_blobs': [d['digest'] for d in registry_manifest['layers']],
              'diff_ids': config['rootfs']['diff_ids'], 'user': runtime['User'], 'volumes': ['/data'],
              'arm64_elf': arm_runtime, 'sources': {p: digest(v) for p, v in files.items()},
              'recipe': {f: digest(read_file(f)) for f in ['Dockerfile', 'compose.yaml', '.dockerignore']},
              'verification': 'Archive digests, layer chain, runtime metadata and source bytes only. No container execution.'}
    atomic_write(PROOF, json.dumps(report, indent=2).encode() + b'\n')
    print(IMAGE, report['sha256'], len(archive), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true', help='Reuse previously verified blobs only')
    parser.add_argument('--fetch-only', action='store_true', help='Check/cache the pinned ARM64 base')
    args = parser.parse_args()
    validated = fetch_base(args.offline)
    if not args.fetch_only:
        build(*validated)
