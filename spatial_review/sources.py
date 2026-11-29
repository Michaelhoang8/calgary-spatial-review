"""Fetch bounded public source layers, retaining exact response bytes and metadata."""
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LICENSE = 'https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa'
SOURCES = {
    'parks': {'dataset': 'g9tt-m7s3', 'catalogue': 'g9tt-m7s3', 'geometry': 'the_geom',
              'fields': ['globalid_guid', 'asset_cd', 'official_park_name', 'site_name', 'community_name', 'city_park_typology', 'life_cycle_status', 'is_park', 'site_area_sqm', 'the_geom']},
    'pathways': {'dataset': 'qndb-27qm', 'catalogue': 'grtb-2v3j', 'geometry': 'the_geom',
                 'fields': ['asset_cd', 'asset_type', 'material', 'life_cycle_status', 'operational', 'the_geom']},
    'natural_areas': {'dataset': 'szzc-mugz', 'catalogue': 'icxc-6yk3', 'geometry': 'multipolygon',
                     'fields': ['natural_area_name', 'asset_type', 'life_cycle_status', 'multipolygon']},
}

def now():
    return datetime.now(timezone.utc).isoformat()

def request(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'CalgarySpatialReview/1.0'}), timeout=120) as response:
        if response.status != 200:
            raise ValueError(f'HTTP {response.status}')
        content = response.read(80_000_001)
        if len(content) > 80_000_000:
            raise ValueError('Source exceeds the configured 80 MB response bound')
        return content

def atomic_json(path, data, indent=2):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False, encoding='utf-8', newline='\n') as handle:
        temporary = Path(handle.name)
        json.dump(data, handle, indent=indent, ensure_ascii=False, allow_nan=False)
        handle.write('\n')
    os.replace(temporary, path)

def fetch():
    started = now()
    raw = ROOT / 'data/raw'
    raw.mkdir(parents=True, exist_ok=True)
    manifest = {'provider': 'The City of Calgary', 'licence_url': LICENSE, 'started_at_utc': started,
                'source_crs': 'EPSG:4326', 'layers': {}}
    for name, spec in SOURCES.items():
        base = 'https://data.calgary.ca/'
        meta_url = f"{base}api/views/{spec['dataset']}.json"
        count_url = f"{base}resource/{spec['dataset']}.json?" + urllib.parse.urlencode({'$select': 'count(*)'})
        before = json.loads(request(meta_url))
        count = int(json.loads(request(count_url))[0]['count'])
        if count <= 0 or count > 40000:
            raise ValueError(f'{name}: unexpected source size {count}')
        # A single bounded response avoids offset-pagination duplication. Publisher
        # row IDs are snapshot lineage only, not asserted stable business keys.
        url = f"{base}resource/{spec['dataset']}.json?" + urllib.parse.urlencode({
            '$select': ':id as source_row_id,' + ','.join(spec['fields']), '$order': ':id', '$limit': 40000})
        body = request(url)
        rows = json.loads(body)
        after = json.loads(request(meta_url))
        after_count = int(json.loads(request(count_url))[0]['count'])
        if len(rows) != count or after_count != count or before['rowsUpdatedAt'] != after['rowsUpdatedAt']:
            raise ValueError(f'{name}: source changed during retrieval')
        ids = [row['source_row_id'] for row in rows]
        if len(set(ids)) != count:
            raise ValueError(f'{name}: repeated snapshot row identifier')
        digest = hashlib.sha256(body).hexdigest()
        target = raw / f'{name}-{digest}.json.gz'
        compressed = gzip.compress(body, mtime=0)
        if target.exists() and gzip.decompress(target.read_bytes()) != body:
            raise ValueError('Immutable source path already contains different bytes')
        if not target.exists():
            target.write_bytes(compressed)
        manifest['layers'][name] = {**spec, 'catalogue_url': f"https://data.calgary.ca/d/{spec['catalogue']}",
            'request_url': url, 'metadata_url': meta_url, 'row_count': count, 'response_bytes': len(body),
            'response_sha256': digest, 'compressed_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
            'file': target.relative_to(ROOT).as_posix(), 'publisher_updated_at': before['rowsUpdatedAt'],
            'retrieved_at_utc': now(), 'description': before.get('description', '')}
    manifest['finished_at_utc'] = now()
    atomic_json(ROOT / 'data/source-manifest.json', manifest)
    print(json.dumps({name: layer['row_count'] for name, layer in manifest['layers'].items()}))

def load_snapshot(base=ROOT):
    manifest = json.loads((base / 'data/source-manifest.json').read_text(encoding='utf-8'))
    data = {}
    for name, spec in manifest['layers'].items():
        path = (base / spec['file']).resolve()
        if not path.is_relative_to((base / 'data/raw').resolve()):
            raise ValueError('Source path leaves raw data directory')
        compressed = path.read_bytes()
        if hashlib.sha256(compressed).hexdigest() != spec['compressed_sha256']:
            raise ValueError(f'{name}: compressed source hash mismatch')
        body = gzip.decompress(compressed)
        if hashlib.sha256(body).hexdigest() != spec['response_sha256']:
            raise ValueError(f'{name}: response hash mismatch')
        rows = json.loads(body)
        if len(rows) != spec['row_count'] or len({r['source_row_id'] for r in rows}) != len(rows):
            raise ValueError(f'{name}: source row reconciliation failed')
        data[name] = rows
    return manifest, data

if __name__ == '__main__':
    fetch()
