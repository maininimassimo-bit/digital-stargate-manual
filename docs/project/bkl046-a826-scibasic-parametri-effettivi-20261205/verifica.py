from astropy.io import fits
import hashlib,io,json,re,sys
from pathlib import Path
root=Path(sys.argv[1])
sci=root/'BKL046-30Dor-A826-proiezione-IFU24-20261204'
work=root/'BKL046-30Dor-A826-scibasic-quattro-pose-20261205'
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(sci/'acquisizione.json').read_bytes()
assert sha(raw)=='8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290'
inputs=json.loads(raw)
def parameters(h,pipe):
    assert h['ESO PRO REC1 ID']=='muse_scibasic' and h['ESO PRO REC1 PIPE ID']==pipe
    r={}
    for c in h.cards:
        if not re.fullmatch(r'ESO PRO REC1 PARAM\d+ NAME',c.keyword):continue
        key=str(c.value).removeprefix('muse.muse_scibasic.')
        assert key not in r and c.keyword.removesuffix('NAME')+'VALUE' in h
        r[key]=h[c.keyword.removesuffix('NAME')+'VALUE']
    assert len(r)==26
    return r
historic=[]
for row in inputs:
    b=(sci/row['name']).read_bytes()
    assert sha(b)==row['sha256']
    h=fits.getheader(io.BytesIO(b))
    assert h['ARCFILE']==row['id']+'.fits'
    historic.append(parameters(h,'muse/1.6.1'))
assert len(historic)==4 and all(x==historic[0] for x in historic) and historic[0]['nifu']=='-1'
witness=[]
differences={}
for pose in range(1,5):
    for ifu in range(1,25):
        d=work/'base-scientifica'/f'posa-{pose:02d}'/f'IFU-{ifu:02d}'
        file=f'PIXTABLE_OBJECT_0001-{ifu:02d}.fits'
        receipt=(d/'riscontro.json').read_bytes()
        product=json.loads(receipt)['products'][file]
        assert (d/'exit-code.txt').read_text().strip()=='0' and re.fullmatch('[a-f0-9]{64}',product)
        hdr=fits.getheader(d/file)
        effective=parameters(hdr,'muse/2.8.7')
        assert effective['nifu']==str(ifu) and effective.keys()==historic[pose-1].keys()
        mismatch={k:{'effective':v,'historical':historic[pose-1][k]} for k,v in effective.items()
                  if k!='nifu' and v!=historic[pose-1][k]}
        if mismatch:differences[f'{pose:02d}/{ifu:02d}']=mismatch
        witness.append(dict(pose=pose,ifu=ifu,headerSha256=sha(hdr.tostring().encode('ascii')),
                            archivedProductSha256=product,localReceiptSha256=sha(receipt)))
assert len(witness)==96
r=dict(schema='BKL046_A826_SCIBASIC_EFFECTIVE_PARAMETERS_SAMPLE_V1',
       historicSourceCubes=[row['id'] for row in inputs],historicalParameters=historic[0],
       verifiedModernPrimaryHeaders=len(witness),comparedParametersExcludingNifu=25,
       nifuTreatment='Historical combined selection -1; regenerated products ran individually at nifu 1 to 24 for each exposure.',
       observedNonNifuDifferences=differences,witnesses=witness,
       productHashesTakenFromPreviouslyVerifiedArchiveReceipts=True,independentFullProductRehashExecuted=False,
       pixelEquivalenceProved=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
print(sha(b),len(witness),len(differences))