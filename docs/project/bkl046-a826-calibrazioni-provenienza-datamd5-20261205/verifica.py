import hashlib,io,json,sys,tarfile
from pathlib import Path
from astropy.io import fits

root=Path(sys.argv[1])
ref=root/'BKL046-30Dor-A826-tabelle-effettive-ESO-20261204'
sci=root/'BKL046-30Dor-A826-proiezione-IFU24-20261204'
post=root/'BKL046-30Dor-A826-scipost-ingressi-20261205'
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(ref/'riscontro.json').read_bytes()
assert sha(raw)=='a6d09d614a3afe3e679156fdb2ef18a52b277adc1af89f157998ab4db2ce45cd'
evidence=json.loads(raw)
parents=root/'BKL046-30Dor-MUSE-cubo-ESO-20261203'/'ADP.2016-07-14T14-17-17.826.fits'
combined=fits.getheader(parents)
assert sha(combined.tostring().encode('ascii'))==evidence['parentPrimaryHeaderSha256']
raw=(sci/'acquisizione.json').read_bytes()
assert sha(raw)=='8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290'
headers=[(combined['ARCFILE'],combined)]
for r in json.loads(raw):
    b=(sci/r['name']).read_bytes()
    assert sha(b)==r['sha256']
    h=fits.getheader(io.BytesIO(b))
    assert h['ARCFILE']==r['id']+'.fits'
    headers.append((h['ARCFILE'],h))
assert len(headers)==5
pins={
 'LSF_PROFILE':('M.MUSE.2023-07-03T08-26-04.283.fits','f1f6235369bce2331173a7a18a0e044627b92fb1cbfeed80715da371aaaca592'),
 'STD_RESPONSE':('M.MUSE.2016-05-23T12-13-32.820.fits','a3b5db31f34dcb66ded836d6983aec91668a79aa202d4e0f99b4ae0ea2eb55c4'),
 'STD_TELLURIC':('M.MUSE.2016-05-23T12-14-04.343.fits','319d1a020f0ab1f1526f01d9312c7eb71f5529aecae4626d0929b942badb694b')}
cals={}
for cat,(name,want) in pins.items():
    data=(ref/name).read_bytes()
    assert sha(data)==want
    digest=hashlib.md5(usedforsecurity=False)
    with fits.open(io.BytesIO(data),memmap=False) as t:
        for unit in t:
            pos=unit.fileinfo()
            digest.update(data[pos['datLoc']:pos['datLoc']+pos['datSpan']])
        recorded=t[0].header
        assert digest.hexdigest()==recorded['DATAMD5'] and recorded['ESO PRO CATG']==cat
        leaf=recorded['ORIGFILE']
    cals[cat]=dict(archiveLeaf=name,originalLeaf=leaf,sha256=want,dataMd5=digest.hexdigest())
r=[]
for name,h in headers:
    assert h['ESO PRO REC2 ID']=='muse_scipost' and h['ESO PRO REC2 PIPE ID']=='muse/1.6.1'
    observed={}
    for card in h.cards:
        key=card.keyword
        if key.startswith('ESO PRO REC2 CAL') and key.endswith(' CATG') and card.value in cals:
            category=card.value
            assert category not in observed
            prefix=key.removesuffix('CATG')
            assert h[prefix+'NAME']==cals[category]['originalLeaf']
            assert h[prefix+'DATAMD5']==cals[category]['dataMd5']
            observed[category]=h[prefix+'DATAMD5']
    assert observed.keys()==cals.keys()
    r.append(dict(archiveName=name,recipe='muse_scipost',pipeline='muse/1.6.1',matchedDataMd5=observed))
expected={x['originalLeaf']:x['sha256'] for x in cals.values()}
staged=[]
for pose in range(1,5):
    with tarfile.open(post/f'pacchetto-posa-{pose:02d}'/'ingressi.tar',mode='r:') as t:
        seen={}
        for m in t:
            leaf=m.name.rsplit('/',1)[-1]
            if m.isfile() and leaf in expected:
                assert leaf not in seen and sha(t.extractfile(m).read())==expected[leaf]
                seen[leaf]=expected[leaf]
        assert seen==expected
    staged.append(pose)
result=dict(schema='BKL046_A826_HISTORICAL_SCIPOST_CALIBRATION_DATAMD5_V1',historicalHeaders=r,
            calibrationFiles=cals,stagedPackagesWithExactArchiveFiles=staged,
            historicalPrimaryHeaderByteIdentityProved=False,historicalSkyProductsDataMd5Available=False,
            scientificEquivalenceVerified=False,scientificClosuresAdded=0)
b=(json.dumps(result,indent=2)+'\n').encode()
with Path(sys.argv[2]).open('xb') as f:f.write(b)
print(sha(b))