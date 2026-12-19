"""Generate the app's complete catalogue. A failed fetch never replaces the last good catalogue."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ('id', 'file', 'title', 'sheikhKey', 'sheikh', 'session', 'day', 'format', 'url', 'logo', 'year')

def https(url):
    if not isinstance(url, str) or urlsplit(url).scheme != 'https' or not urlsplit(url).hostname:
        raise ValueError(f'Expected HTTPS URL: {url}')
    return url

def read_remote(url):
    with urlopen(Request(https(url), headers={'User-Agent':'RamadanTafsirCatalogue/1.0','Cache-Control':'no-cache'}), timeout=40) as response:
        https(response.geturl())
        raw = response.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError('JSON too large')
        return json.loads(raw)

def year(value):
    if isinstance(value, bool) or not re.fullmatch(r'[1-9][0-9]{3}', str(value)):
        raise ValueError(f'Invalid year: {value}')
    return int(value)

def valid(row):
    row = dict(row)
    for k in FIELDS:
        if k not in row:
            raise ValueError(f'Missing {k}')
    for k in ('id','file','title','sheikhKey','sheikh','session','format'):
        if not isinstance(row[k], str) or not row[k].strip():
            raise ValueError(f'Invalid {k}')
    row['year'] = year(row['year'])
    if row['day'] is not None and (type(row['day']) is not int or not 1 <= row['day'] <= 31):
        raise ValueError('Invalid day')
    https(row['url'])
    if not re.fullmatch(r'logo/[A-Za-z0-9_.-]+', row['logo']):
        https(row['logo'])
    return {k: row[k] for k in FIELDS}

def normalize_base(row):
    row = dict(row)
    if 'year' not in row:
        # Legacy file names contain the year before the two-digit day.
        m = re.search(r'(\d{4})\d{2}\.[^.]+$', row['file'])
        row['year'] = int(m.group(1)) if m else 2026
    return valid(row)

def source_rows(source, get):
    url = https(source['url'])
    doc = get(url)
    if source['type'] == 'flat':
        if not isinstance(doc, list) or not doc:
            raise ValueError('Expected nonempty flat array')
        return [valid(r) for r in doc]
    if source['type'] != 'yearly_collections' or doc['schema_version'] != 1:
        raise ValueError('Unknown catalogue schema')
    if not doc['collections']:
        raise ValueError('Empty collection index')
    result, seen_years = [], set()
    for c in doc['collections']:
        y = year(c['year'])
        if y in seen_years: raise ValueError('Duplicate year')
        seen_years.add(y)
        if c['file'] != f'ramadan-tafsir/{y}.json':
            raise ValueError('Unexpected collection file')
        data = get(urljoin(url, c['file']))
        if year(data['year']) != y or len(data['tracks']) != c['count']:
            raise ValueError(f'Incomplete year {y}')
        ids = set()
        for t in data['tracks']:
            if year(t['year']) != y or not isinstance(t['id'], str) or not t['id'] or t['id'] in ids:
                raise ValueError('Invalid or duplicate track')
            ids.add(t['id'])
            stream = https(t['audio_url'])
            result.append(valid({
                'id': f"{source['sheikhKey']}:{y}:{t['id']}",
                'file': unquote(urlsplit(stream).path.rsplit('/',1)[-1]) or t['id'],
                'title': t['title'], 'sheikhKey': source['sheikhKey'], 'sheikh': source['sheikh'],
                'session': 'Tafsir', 'day': t['day'], 'format': 'MP3', 'url': stream,
                'logo': source['logo'], 'year': y
            }))
    if not result: raise ValueError('No recordings in source')
    return result

def merge(base, config, get):
    if config['schema_version'] != 1: raise ValueError('Unsupported sources schema')
    rows, slots, ids = [], set(), set()
    identity = {}
    def add(r, *, external=False):
        key = r['sheikhKey']
        value = (r['sheikh'],r['logo'])
        if key in identity and identity[key] != value:
            # Keep existing name and artwork for all years of this scholar.
            r = dict(r, sheikh=identity[key][0], logo=identity[key][1])
        else: identity[key] = value
        slot = (key,r['year'],r['session'],r['day'])
        if r['id'] in ids: raise ValueError(f"Duplicate ID: {r['id']}")
        # A legacy item wins if the archive provides the same day/session.
        if external and r['day'] is not None and slot in slots: return
        rows.append(r); ids.add(r['id'])
        if not external: slots.add(slot)
    for item in base: add(normalize_base(item))
    for source in config['sources']:
        for row in source_rows(source,get): add(row,external=True)
    if not rows: raise ValueError('Empty merged catalogue')
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot',type=Path,help='Local Rijiyar Lemo data directory for seed/testing only')
    args=parser.parse_args()
    base=json.loads((ROOT/'catalogue/base-audios.json').read_text(encoding='utf-8'))
    config=json.loads((ROOT/'catalogue/sources.json').read_text(encoding='utf-8'))
    def get(url):
        if args.snapshot:
            prefix=config['sources'][0]['url'].rsplit('/',1)[0]+'/'
            if not url.startswith(prefix): raise ValueError('Not in snapshot')
            return json.loads((args.snapshot/url[len(prefix):]).read_text(encoding='utf-8'))
        return read_remote(url)
    rows=merge(base,config,get)
    out=ROOT/'catalogue/audios.json'
    temp=out.with_suffix('.tmp')
    temp.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    temp.replace(out)
    print(f'Published {len(rows)} tracks across {len({x["sheikhKey"] for x in rows})} scholars')
if __name__ == '__main__': main()
