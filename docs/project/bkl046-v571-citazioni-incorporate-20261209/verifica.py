"""Classify archived external URLs as structured references or prose."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from zipfile import ZipFile


DISK = Path('O:/')
NAME = 'BKL046-v571-v1146-capsula-locale.zip'
CAPSULES = (Path(r'U:\coordinatore-r4-bkl046')/NAME, DISK/'BKL046-v571-local-capsule-v1'/NAME)
CAPSULE_SHA = '16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd'
PATTERN = re.compile(r'https?://[^\s"<>\\\x00-\x1f]{4,2048}',re.IGNORECASE)
PI_SCHEMAS = {frozenset(['accessed','authors','lastUpdated','published','url']):'documentationCitation',
              frozenset(['capability','checked','status','url']):'capabilityReference'}


def exact(path, pin):
    data = path.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(f'Unexpected file {path.name}')
    return data


def strings(value, fields=frozenset(), label=''):
    if type(value) is dict:
        names = frozenset(value)
        for key,item in value.items():
            yield from strings(item,names,key)
    elif type(value) is list:
        for item in value:
            yield from strings(item,fields,label)
    elif type(value) is str:
        yield value, fields, label


def classify(raw, known):
    urls, pixinsight = Counter(), Counter()
    for text,fields,label in strings(json.loads(raw)):
        for match in PATTERN.finditer(text):
            domain = urlsplit(match.group()).hostname
            if domain not in known:
                continue
            standalone = text.strip() == match.group()
            urls[domain,standalone] += 1
            if domain == 'pixinsight.com':
                if label != 'url' or not standalone or fields not in PI_SCHEMAS:
                    raise ValueError('Unclassified PixInsight URL context')
                pixinsight[PI_SCHEMAS[fields]] += 1
    return urls,pixinsight


def inspect(path, scope, known):
    exact(path,CAPSULE_SHA)
    counts, occurrences, pi = Counter(),Counter(),Counter()
    report_rows = {}
    with ZipFile(path) as a, a.open('objects/Conoscenza-PixInsight-v1.146.json') as s:
        for row in scope:
            s.seek(row['start'])
            raw = s.read(row['endExclusive']-row['start'])
            if sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('Historical report differs')
            urls,pixinsight = classify(raw,known)
            if not urls:
                raise ValueError('No recognized host in an indexed report')
            counts.update(set(domain for domain,_ in urls))
            occurrences.update(urls)
            pi.update(pixinsight)
            report_rows[row['id']] = {'reportSha256':row['sha256'],
                'structuredUrlValues':sum(n for (_,alone),n in urls.items() if alone),
                'urlOccurrencesInProse':sum(n for (_,alone),n in urls.items() if not alone),
                'pixInsightReferencesByContext':dict(pixinsight)}
    by_host = {host:{'reports':counts[host], 'standaloneUrlValues':occurrences[host,True],
                    'urlOccurrencesInProse':occurrences[host,False]} for host in sorted(known)}
    return {'hostSummary':by_host, 'pixInsightReferencesByContext':dict(pi), 'reports':report_rows}


def main():
    origin = json.loads(exact(DISK/'BKL046-v571-fonti-incorporate-v1/riscontro.json',
        'e939a73e25bafeba1fc63853ba7f56f69af9213c3b9ab0c41aa4a10398712037'))
    indexed = json.loads(exact(DISK/'BKL046-v571-perimetro-consegna-v1/perimetro-locale.json',
        'a1b04118f9469deb6ed07f97398da1757de3df246f98aa2e8b600ae5601015fe'))
    with_url = {row['id']:row['sha256'] for row in origin['reports'] if row['urlHostMatches']}
    scope = sorted([row for row in indexed['embeddedReports'] if row['id'] in with_url],key=lambda row:row['start'])
    if len(with_url) != 50 or with_url != {row['id']:row['sha256'] for row in scope}:
        raise ValueError('Recognized-host report selection differs')
    first,second = map(lambda path:inspect(path,scope,set(origin['reportsPerHost'])),CAPSULES)
    if first != second:
        raise ValueError('Physical copies differ')
    if origin['reportsPerHost'] != {host:row['reports'] for host,row in first['hostSummary'].items()}:
        raise ValueError('Known host coverage differs')
    print(json.dumps({'protocol':'BKL046_V571_STRUCTURED_URL_CONTEXT_V1','capsuleSha256':CAPSULE_SHA,
        'verifiedCapsuleCopies':2,'indexedReportsWithKnownHosts':50,'findings':first,
        'sourcePayloadAbsenceProven':False,'mixedCapsuleClearanceVerified':False,
        'publicationPayloadTransferred':False,'publisherInvoked':False},sort_keys=True,indent=2))


if __name__ == '__main__':
    main()
