from astropy.io import fits
import hashlib,io,json,sys,tarfile
from pathlib import Path
root=Path(sys.argv[1])
sci=root/'BKL046-30Dor-A826-proiezione-IFU24-20261204'
stage=root/'BKL046-30Dor-A826-scibasic-quattro-pose-20261205'
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(sci/'acquisizione.json').read_bytes()
assert sha(raw)=='8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290'
history={}
for r in json.loads(raw):
    b=(sci/r['name']).read_bytes()
    assert sha(b)==r['sha256']
    h=fits.getheader(io.BytesIO(b))
    assert h['ARCFILE']==r['id']+'.fits' and h['ESO PRO REC1 ID']=='muse_scibasic'
    rows={}
    for i in range(1,7):
        k=f'ESO PRO REC1 CAL{i} '
        rows[h[k+'CATG']]=(h[k+'NAME'],h[k+'DATAMD5'])
    history[r['id']]=rows
assert len(history)==4
expected=next(iter(history.values()))
assert all(row==expected for row in history.values())
manifest=(stage/'ingressi-statici.json').read_bytes()
m=json.loads(manifest)
assert len(m['orderedBranches'])==4
cals={}
for cat,(leaf,digest) in expected.items():
    expected_asset=m['assets'][leaf]['name']
    assert all([x['asset'] for x in branch['orderedSof'] if x['role']==cat]==[expected_asset] for branch in m['orderedBranches'])
    cals[expected_asset]=(cat,leaf,digest,m['assets'][leaf]['source']['sha256'])
results={}
with tarfile.open(stage/'ingressi-statici.tar',mode='r:') as t:
    for member in t:
        leaf=member.name.rsplit('/',1)[-1]
        if not member.isfile() or leaf not in cals:continue
        cat,name,want,want_sha=cals[leaf]
        with t.extractfile(member) as f:
            with fits.open(f,mode='readonly',memmap=False,lazy_load_hdus=False) as archive:
                h=archive[0].header
                assert h['ORIGFILE']==name and h['ESO PRO CATG']==cat and h['DATAMD5']==want
                indices=[(unit.fileinfo()['datLoc'],unit.fileinfo()['datSpan']) for unit in archive]
        byte_hash=hashlib.sha256()
        data_hash=hashlib.md5(usedforsecurity=False)
        previous=0
        with t.extractfile(member) as f:
            def consume(n, include_data):
                assert n>=0
                while n:
                    b=f.read(min(n,4<<20))
                    assert b
                    byte_hash.update(b)
                    if include_data:data_hash.update(b)
                    n-=len(b)
            for start,size in indices:
                consume(start-previous,False)
                consume(size,True)
                previous=start+size
            consume(member.size-previous,False)
            assert not f.read(1)
        assert byte_hash.hexdigest()==want_sha, (cat,byte_hash.hexdigest(),want_sha)
        assert cat not in results
        results[cat]=dict(stageAsset=leaf,originalFile=name,bytes=member.size,historicalDataMd5=want,calculatedDataMd5=data_hash.hexdigest(),dataMd5Matches=data_hash.hexdigest()==want,sha256=want_sha)
        print(cat,member.size,data_hash.hexdigest(),want,flush=True)
assert results.keys()==expected.keys()
r=dict(schema='BKL046_A826_SCIBASIC_CALIBRATION_DATAMD5_V1',historicalCubes=list(history),
       matchedCalibrations=results,stageManifestSha256=sha(manifest),matchedBranches=4,
       fullCalibrationDataStreamsRehashed=True,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
print(sha(b),flush=True)