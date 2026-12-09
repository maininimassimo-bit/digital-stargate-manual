"""Verify the licence references in the five flagged historical reports."""
from base64 import b64decode
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile


DISK = Path('O:/')
NAME = 'BKL046-v571-v1146-capsula-locale.zip'
CAPSULES = (Path(r'U:\coordinatore-r4-bkl046')/NAME, DISK/'BKL046-v571-local-capsule-v1'/NAME)
CAPSULE_SHA = '16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd'
LICENSE_SHA = '33cb0b94c146fadf81b83beb1e67d7aa7944bc77ecdd5aa911ee1d94e1817e77'
GIT_BLOB = '3fb99be505bfe91318201729ef352121070eacae'
COMMIT = '349e9a435d81de50b4c09bc4afb14548acc2c9ac'
UPSTREAM = f'https://raw.githubusercontent.com/gaia-dpci/GaiaXPy/{COMMIT}/LICENSE'
API_BLOB = f'https://api.github.com/repos/gaia-dpci/GaiaXPy/git/blobs/{GIT_BLOB}'
TERMS = re.compile(rb'licen[cs]e|copyright|redistribution|rights holder|public domain|cc[- ]by| Creative Commons',re.I)


def exact(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f'Unexpected file {path.name}')
    return raw


def objects(value):
    if type(value) is dict:
        yield value
        for item in value.values():
            yield from objects(item)
    if type(value) is list:
        for item in value:
            yield from objects(item)


def classify(raw):
    matches = [m for m in TERMS.finditer(raw)
               if not (raw[max(0,m.start()-26):m.start()].endswith(b'EphemerisFile#__property_')
                       and raw[m.end():m.end()+2] == b'__')]
    if not matches or any(m.group().lower() != b'license' for m in matches):
        raise ValueError('Additional textual rights term present')
    candidates = []
    count = 0
    for row in objects(json.loads(raw)):
        names = [row.get(k) for k in ('file','name','path')]
        labels = [name for name in names if name in ('LICENSE','Source-GaiaXPy-real-LICENSE','Source-GaiaXPy-LICENSE-v1.txt')]
        if not labels:
            continue
        if names[2] == 'LICENSE':
            if (row.get('sha'),row.get('size'),row.get('url')) != (GIT_BLOB,1511,API_BLOB):
                raise ValueError('Unexpected LICENSE Git object')
            candidates.append('gitBlob')
        else:
            if row.get('sha256') != LICENSE_SHA or row.get('url',UPSTREAM) != UPSTREAM:
                raise ValueError('Historical licence reference differs')
            candidates.append('sha256')
        count += len(labels) + int(row.get('url') == UPSTREAM)
    if len(candidates) != 1 or count != len(matches):
        raise ValueError('Rights-term coverage does not match the structured references')
    return {'unclassifiedTermsResolved':count,'referenceType':candidates[0]}


def observe(path,rows):
    capsule = exact(path,CAPSULE_SHA)
    with ZipFile(path) as archive, archive.open('objects/Conoscenza-PixInsight-v1.146.json') as knowledge:
        if sha256(archive.read('objects/Source-GaiaXPy-real-LICENSE')).hexdigest() != LICENSE_SHA:
            raise ValueError('Archived license differs')
        report = {}
        for row in rows:
            knowledge.seek(row['start'])
            raw = knowledge.read(row['endExclusive']-row['start'])
            if sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('Historical embedded report differs')
            report[row['id']] = {**classify(raw),'reportSha256':row['sha256']}
    if path.read_bytes() != capsule:
        raise ValueError('Capsule changed during read')
    return report


def verify_upstream():
    response = subprocess.run(['gh','api',f'repos/gaia-dpci/GaiaXPy/contents/LICENSE?ref={COMMIT}'],
        check=True,capture_output=True,timeout=30)
    data = json.loads(response.stdout)
    raw = b64decode(''.join(data['content'].split()),validate=True)
    git_object = b'blob '+str(len(raw)).encode()+b'\0'+raw
    if (data['encoding'] != 'base64' or data['sha'] != GIT_BLOB or len(raw) != data['size'] or
            sha256(raw).hexdigest() != LICENSE_SHA or sha1(git_object).hexdigest() != GIT_BLOB):
        raise ValueError('Upstream pinned license differs')


def main():
    prior = json.loads(exact(DISK/'BKL046-v571-fonti-incorporate-v1/contesto-termini-verificato.json',
        'd4785db22b5e8d43d9d5b28029cc4576874c735d2611f20b3c1a25c9f11358c4'))
    scope = json.loads(exact(DISK/'BKL046-v571-perimetro-consegna-v1/perimetro-locale.json',
        'a1b04118f9469deb6ed07f97398da1757de3df246f98aa2e8b600ae5601015fe'))
    wanted = {k:v['unclassified'] for k,v in prior['reports'].items() if v['unclassified']}
    if len(wanted) != 5:
        raise ValueError('Review scope differs')
    rows = sorted([row for row in scope['embeddedReports'] if row['id'] in wanted],key=lambda row:row['start'])
    first,second = map(lambda path:observe(path,rows),CAPSULES)
    if first != second or wanted != {key:row['unclassifiedTermsResolved'] for key,row in first.items()}:
        raise ValueError('Coverage or physical copies differ')
    verify_upstream()
    print(json.dumps({'protocol':'BKL046_V571_GAIAXPY_EMBEDDED_LICENSE_CONTEXT_V1',
        'capsuleSha256':CAPSULE_SHA,'licenseSha256':LICENSE_SHA,'upstreamSourceCommit':COMMIT,'licenseGitBlob':GIT_BLOB,
        'reports':first,'capsuleCopiesVerified':2,'upstreamLicenseBytesVerified':True,
        'mixedCapsuleClearanceVerified':False,'publicationPayloadTransferred':False,'publisherInvoked':False},
        sort_keys=True,indent=2))


if __name__ == '__main__':
    main()
