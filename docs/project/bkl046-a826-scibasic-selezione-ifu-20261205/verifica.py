import hashlib,io,json,re,sys,tarfile
from pathlib import Path
p,out=map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
prior=(p/'BKL046-A826-scibasic-parametri-effettivi-20261205'/'riscontro.json').read_bytes()
assert sha(prior)=='c0517651619111125688c902bfd161acade90e28c61f7a353efca9ae144b11f5'
expected=json.loads(prior)
assert expected['historicalParameters']['merge']=='false' and expected['historicalParameters']['nifu']=='-1'
assert expected['verifiedModernPrimaryHeaders']==96 and not expected['observedNonNifuDifferences']
kit=p/'BKL046-30Dor-A826-mappa-calibrazioni-20261204'
rows={}
for v in ('1.6','1.6.2','2.8.7'):
    if v!='2.8.7':
        with tarfile.open(kit/f'muse-kit-{v}.tar.gz') as outer:
            raw=outer.extractfile(f'muse-kit-{v}/muse-{v}.tar.gz').read()
        t=tarfile.open(fileobj=io.BytesIO(raw))
    else:t=tarfile.open(p/'BKL046-30Dor-A826-scipost-ingressi-20261205'/'cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz')
    with t:b=t.extractfile(f'muse-{v}/recipes/muse_scibasic_z.c').read()
    src=b.decode()
    single,remaining=src.split('if (params.nifu > 0) {',1)[1].split('} else if (params.nifu < 0)',1)
    parallel=remaining.split('} else { /* serial processing */',1)[0]
    assert 'muse_scibasic_compute(proc, &params)' in single and 'donotmerge = CPL_TRUE;' in single
    assert re.search(r'for \(nifu = 1; nifu <= kMuseNumIFUs; nifu\+\+\)',parallel)
    assert 'pars->nifu = nifu;' in parallel and 'muse_scibasic_compute(proc, pars)' in parallel
    assert 'if (params.merge && !donotmerge)' in src
    rows[v]=dict(dispatcherSha256=sha(b),singleAndParallelUseSameComputeWithinVersion=True,
                 parallelBranchAssignsIndividualNifu=True,mergeGuardRequiresExplicitMerge=True)
assert rows['1.6']==rows['1.6.2']
r=dict(schema='BKL046_A826_SCIBASIC_IFU_DISPATCH_V1',parameterEvidenceSha256=sha(prior),
       dispatchers=rows,historicalRecordedMergeDisabled=True,observedSeparateIfuProducts=96,
       historical161ExactSourceAvailable=False,concurrencyNumericEquivalenceVerified=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
with out.open('xb') as f:f.write(b)
print(sha(b))