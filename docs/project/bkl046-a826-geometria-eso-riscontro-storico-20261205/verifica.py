from astropy.io import fits
import hashlib,io,json,sys,tarfile
from pathlib import Path
root=Path(sys.argv[1])
kit=root/'BKL046-A826-LSF-kit-ESO-20261205'
table=root/'BKL046-30Dor-A826-mappa-calibrazioni-20261204'
def sha(b):return hashlib.sha256(b).hexdigest()
wanted='b9a40d59f7976b960afcff18bd6452a2'
observed='9b4e79134563056c1567e10914eaea75'
def inspect(raw):
    with fits.open(io.BytesIO(raw),memmap=False) as t:
        def block(h):
            i=h.fileinfo()
            return raw[i['datLoc']:i['datLoc']+i['datSpan']]
        data=b''.join(block(h) for h in t)
        assert len(t)==2 and len(t[1].data)==1152 and len(t[1].data.dtype.names)==11
        return data,dict(fileSha256=sha(raw),headerDataMd5=t[0].header['DATAMD5'],
                         calculatedDataMd5=hashlib.md5(data,usedforsecurity=False).hexdigest(),
                         allFitsChecksumsValid=all(h.verify_checksum()==h.verify_datasum()==1 for h in t))
stage,stage_stats=inspect((table/'GEOMETRY_TABLE-calselector.fits').read_bytes())
control,control_stats=inspect((table/'GEOMETRY_TABLE-legacy.fits').read_bytes())
assert stage==control and stage_stats['calculatedDataMd5']==observed and stage_stats['headerDataMd5']==wanted
assert control_stats['headerDataMd5']==observed
rows=[]
for name,archive_pin,nested,leaf in [
    ('muse-calib-legacy-2014-10-01.tar.gz','51263cdcf40ea3762b984c671fed117fb44db376caa6f3c30c2bbfb0323d6a2d',None,'cal/geometry_table_wfm-2014-07-29.fits'),
    ('muse-kit-0.18.5-1.tar.gz','d87a6a233daf99476f523fe8fbdf3bc1cdf3b54918d2c624d567d1b8e17950ff','muse-kit-0.18.5-1/muse-calib-0.18.5.tar.gz','muse-calib-0.18.5/cal/geometry_table_wfm.fits'),
    ('muse-kit-0.18.5-3.tar.gz','a360f83fadf64fee689cbe08a974cfaa806be4b08b5af9292b40f65b1fded7d3','muse-kit-0.18.5-3/muse-calib-0.18.5.tar.gz','muse-calib-0.18.5/cal/geometry_table_wfm.fits'),
]:
    b=(kit/name).read_bytes()
    assert sha(b)==archive_pin
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        if nested:
            with tarfile.open(fileobj=io.BytesIO(t.extractfile(nested).read())) as x: raw=x.extractfile(leaf).read()
        else:raw=t.extractfile(leaf).read()
    data,row=inspect(raw)
    assert data==stage and row['headerDataMd5']==wanted and row['calculatedDataMd5']==observed
    rows.append(dict(url='https://ftp.eso.org/pub/dfs/pipelines/muse/'+name,archiveSha256=archive_pin,
                     nestedMember=nested,fitsMember=leaf,dataBlocksByteIdenticalToStaged=True,**row))
a=(root/'BKL046-A826-scibasic-DATAMD5-20261205'/'riscontro.json').read_bytes()
j=json.loads(a)['matchedCalibrations']['GEOMETRY_TABLE']
assert j['historicalDataMd5']==wanted and j['calculatedDataMd5']==observed and j['sha256']==stage_stats['fileSha256']
r=dict(schema='BKL046_A826_GEOMETRY_LEGACY_HEADER_DATA_DISAGREEMENT_V1',historicalScibasicEvidenceSha256=sha(a),
       dataBlockBytes=len(stage),calSelector=stage_stats,comm2bLegacy=control_stats,official2014Archives=rows,
       historicalExecutedDataMd5IndependentlyMatched=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
print(sha(b))