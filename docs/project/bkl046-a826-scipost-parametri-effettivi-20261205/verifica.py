from astropy.io import fits
from decimal import Decimal, InvalidOperation
import hashlib,json,re,sys
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()

def normalize(key,value):
    if value is None:return None
    s=str(value).strip()
    if key=='pixfrac':
        p=[Decimal(x) for x in s.split(',')]
        if len(p)==1:return p*3
        if len(p)==2:return [p[0],p[0],p[1]]
        if len(p)==3:return p
        raise ValueError('Invalid pixfrac arity')
    if s.lower() in ('true','false'):return s.lower()
    try:
        n=Decimal(s)
        if n.is_finite():return n
    except InvalidOperation:
        pass
    return s

def compare(header,expected):
    records=[k.removesuffix('ID') for k in header if re.fullmatch(r'ESO PRO REC\d+ ID',k)
             and header[k]=='muse_scipost']
    if len(records)!=1:raise ValueError('FITS does not identify a unique scipost recipe')
    r=records[0]
    if header.get(r+'PIPE ID')!='muse/2.8.7':raise ValueError('Unexpected effective pipeline')
    opts={}
    for k in header:
        if not re.fullmatch(re.escape(r)+r'PARAM\d+ NAME',k):continue
        name=str(header[k]).removeprefix('muse.muse_scipost.')
        value_key=k.removesuffix('NAME')+'VALUE'
        if name in opts or value_key not in header:raise ValueError('Invalid parameter record')
        opts[name]=header[value_key]
    common=sorted(set(opts)&set(expected))
    differing={k:dict(historical=expected[k],effective=opts[k])
               for k in common if normalize(k,expected[k])!=normalize(k,opts[k])}
    return dict(observed=opts,missingHistoricalParameters=sorted(set(expected)-set(opts)),
                additionalEffectiveParameters=sorted(set(opts)-set(expected)),differentSharedParameters=differing,
                matchedHistoricalParameters=len(common)-len(differing))

def evaluate(archive,history,out):
    base=Path(archive)
    prior=Path(history).read_bytes()
    if sha(prior)!='946d9dad73440277544ed0f93b6c8d9cf153988446082e9aeca59cba8d5bacce':
        raise ValueError('Historical contract SHA-256 differs')
    expected=json.loads(prior)['historicalParameters']
    evidence=(base/'riscontro-scipost.json').read_bytes()
    rec=json.loads(evidence)
    if not rec.get('archiveContentVerified') or rec.get('verifiedInputIfus')!=24:
        raise ValueError('Verified 24-IFU archive required')
    source=base/'DATACUBE_FINAL.fits'
    product=rec['products'][source.name]
    with source.open('rb') as f:
        digest=hashlib.sha256()
        for block in iter(lambda:f.read(4<<20),b''):digest.update(block)
        if f.tell()!=product['bytes'] or digest.hexdigest()!=product['sha256']:
            raise ValueError('Archived product hash differs')
        f.seek(0)
        hdr=fits.getheader(f)
    measurement=compare(hdr,expected)
    readback=dict(schema='BKL046_A826_SCIPOST_EFFECTIVE_PARAMETER_CHECK_V1',stage=rec['stage'],
                  archiveReceiptSha256=sha(evidence),historicalContractSha256=sha(prior),
                  cubeSha256=product['sha256'],**measurement,scientificClosuresAdded=0)
    with Path(out).open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(readback,indent=2)+'\n')
    print(json.dumps(readback))

if __name__=='__main__':
    evaluate(*sys.argv[1:])