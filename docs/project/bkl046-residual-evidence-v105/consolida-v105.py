"""Reconcile DECam proofs and native prerequisites against the v104 canonical ledger."""
from base64 import b64decode
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path
from subprocess import check_output
import sys
from zipfile import ZipFile,ZIP_DEFLATED

ROOT=Path(__file__).parent
H=Path(r'U:\coordinatore-r4-bkl046')
PARENT=ROOT.parent/'BKL046-rendiconto-v104-preparazione'
REPO='maininimassimo-bit/digital-stargate-manual'
PARENT_REF='6a8855d6ac99a388bc98416c95ed6775d696c5ca'
PRIOR_ZIP='1b60ff036d8fe6edd3a00251d2b5e8c4fee2be87fddbfdd7e54c96b884e73adf'
COVERAGE=dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,
              scientificAxesOpen=25,scientificFamiliesOpen=7,scientificClosures=0)
PRIOR=(
    ('rendiconto-v104.json','ae7fbe7f49f2c9d20ab9f5e90869eedfe57a2871b1039c996f475b4a77a78572'),
    ('conoscenza-v104.json','55e6fec7e5c5509d5bdf9fc404b6472c59e4278620644b228d4c0fb42aca67ee'),
)
SOURCES={
    'shortColour':('BKL046-DECam-pose-brevi-cromatico-v1','94aa0dadbc80f1ad99c14d6db564846a1f55a365d6555d34d8a0248fee259e82',
        'riscontro.json','3fdc490d760227e3c579735b0d9c587b9a819e704abee72e32483ea80910e92e'),
    'm20Thirty':('BKL046-DECam-M20-visite-brevi-v1','5fdc0c40ef0e5a503ce7a222e366c0a5b56359a5435d869122f9dc44d7c1ee25',
        'riscontro.json','49636a7993b7f180031cb406bd151ab371d800e61d8df7c36694786157981dc5'),
    'm20Fifty':('BKL046-DECam-M20-visite-50s-v1','7924be72ffca61738a15375a58931ffc9307ddaa67477a4ff7700d71f16a4542',
        'riscontro.json','a4a5a586a330530c61fd26e0a0cf415eb56079c7d1f1f236895a32966d113e13'),
    'outerWings':('BKL046-DECam-PSF-6arcsec-v1','0b3a79a792d75248ee96ec5f79b99e1adae67ee2559ea73ece22a83778d021b0',
        'riscontro.json','0bd1748ef65a0da6aacaa7d8709690365e8dd0ecaa876eb5830045bcb81fe24d'),
    'affineSky':('BKL046-DECam-PSF-fondo-affine-v1','985a04a387fc05f6b4c4bd32d23a1c56450fcf1a3d1d29e6adf9edac6e68b5f4',
        'riscontro.json','090ba645352a7a1b7e2f1868666dd7735719e845d7be3c45601360fa25f07da3'),
    'gaiaLauncher':('BKL046-MARS-DECam-Gaia-launcher-v2','c4a7b8c7355ee2ae6eebdd01e202ddd3f14e7d58437dcda0bd21adbf44ad1d78',
        'riscontro.json','f21bfe546cd6c0fd41f79f21e2853d9b7e99513722575c38ca73a1b6d6d53fec'),
    'gaiaSignedReadback':('BKL046-MARS-DECam-Gaia-firma-profilo-v1','f3f7428d2bece72c8f63c87551e2b53b994e922d593924981342126344a17d9f',
        'riscontro.json','674b380adb7d6555b06cceb2a1a3a3fd37e9368e1ac2ee1f1854209e15b94b71'),
    'stream34Readiness':('BKL046-Stream34-ripresa-preflight-v1','20f3183f9522cee4bdbc9d03ab748abc1a8694449a6b352f96a9989469c228c3',
        'riscontro.json',None),
}

def encoded(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()

def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()

def write(path,raw):
    with path.open('xb') as f:
        f.write(raw)

def anchor(dirpath,online):
    name='BKL046-rendiconto-v104.zip'
    for path in (H/name,PARENT/name):
        assert digest(path)==PRIOR_ZIP
    rows=[]
    for name,pin in PRIOR:
        prior=(PARENT/name).read_bytes()
        assert sha256(prior).hexdigest()==pin
        with ZipFile(H/'BKL046-rendiconto-v104.zip') as archive:
            assert archive.read(name)==prior
        leaf=f'docs/project/bkl046-residual-evidence-v104/{name}'
        location=dirpath/f'github-{name}'
        if online:
            meta=json.loads(check_output(['gh','api',f'repos/{REPO}/contents/{leaf}?ref={PARENT_REF}']))
            assert meta['path']==leaf and meta['encoding']=='base64'
            raw=b64decode(meta['content'])
            blob=sha1(f'blob {len(raw)}\0'.encode()+raw,usedforsecurity=False).hexdigest()
            assert meta['sha']==blob
            write(location,raw)
        assert location.read_bytes()==prior
        rows.append((json.loads(prior),dict(commit=PARENT_REF,path=leaf,sha256=pin)))
    return rows

def sources():
    out,pins={},{}
    for key,(stem,zip_pin,name,report_pin) in SOURCES.items():
        path=H/(stem+'.zip')
        assert digest(path)==zip_pin
        with ZipFile(path) as archive:
            assert archive.namelist().count(name)==1
            raw=archive.read(name)
        actual=sha256(raw).hexdigest()
        assert report_pin is None or actual==report_pin
        report=json.loads(raw)
        assert report.get('pixInsightStarted',False) is False
        assert report.get('scientificClosures',0)==0
        out[key]=report
        pins[key]=dict(archive=path.name,archiveSha256=zip_pin,member=name,sha256=actual)
    return out,pins

def compact(science):
    shortlist=('uniquePairs','pairOccurrences','nominalContrasts','allBackgroundContrasts','stableSign',
               'affineBetter','finiteSkyDiagnostics','medianRelativePredictionError')
    return {f:{k:v for k,v in row.items() if k in shortlist} for f,row in science['results'].items()}

def build(out,online):
    (ledger,previous_ledger),(knowledge,previous_knowledge)=anchor(out,online)
    assert ledger['coverage']==COVERAGE and ledger['knowledgeSha256']==previous_knowledge['sha256']
    assert len(ledger['axes'])==25 and all(row['open'] is True for row in ledger['axes'])
    assert len(ledger['ownerCriteria'])==19 and all(row['status']=='NOT_YET_SATISFIED' for row in ledger['ownerCriteria'])
    assert ledger['finalKnowledgeAccepted'] is False and ledger['completeGithubTransferVerified'] is False
    reports,pins=sources()
    discoveries=dict(
        shortColour={field:{name:row[name]['pairs'] for name in ('core','wings')}
                     for field,row in reports['shortColour']['results'].items()},
        m20Thirty=reports['m20Thirty']['aggregate'],
        m20Fifty={tag:row['aggregate'] for tag,row in reports['m20Fifty']['programmes'].items()},
        outerWings=compact(reports['outerWings']),
        affineSky=compact(reports['affineSky']))
    assert discoveries['outerWings']['Orion']['nominalContrasts']==3
    assert discoveries['outerWings']['M20']['nominalContrasts']==3
    assert discoveries['affineSky']['M20']['affineBetter']==0
    assert reports['gaiaLauncher']['canonicalAdmissionRequested'] is False and reports['gaiaSignedReadback']['nativeCaptureVerified'] is False
    assert reports['stream34Readiness']['childProcessRequests']==0
    additive='BKL-046-MARS-DECAM-CONOSCENZA-v6-addendum.json'
    addendum=(H/additive).read_bytes()
    addendum_pin='bab05e5acd9f9bd320ec8e97699e2503fe8ab3f4925708d4fdb5404638496919'
    assert sha256(addendum).hexdigest()==addendum_pin
    native=dict(
        stream34=dict(subjectSha256=reports['stream34Readiness']['subjectSha256'],
            evidence='Exact host and installed coordinator reread, negative entry tests.',
            pending='Authenticated trust pin, independent exact-subject ARB and linked RQ, deployment and enrollment, fresh preflight and canonical admission.'),
        gaia=dict(evidence='Launcher trust-pin safeguard and signed console readback tested with fixtures.',
            pending='Production trust and reviews, two separately admitted console qualifications, signed native selector, then slot 221 qualification on the reviewed subject.'),
        nativeCatalogQualified=False,scienceClosures=0)
    catalog=dict(schema='BKL046_KNOWLEDGE_ADDENDUM_V105',parentSha256=previous_knowledge['sha256'],
        baseVersion=knowledge['baseVersion'],baseDeliverySha256=knowledge['baseDeliverySha256'],
        localDecamAddendum=dict(path=additive,sha256=addendum_pin),sourcePins=pins,findings=discoveries,
        nativeTransition=native,scientificClosures=0,finalKnowledgeAccepted=False)
    kw=encoded(catalog)
    mapping={
        'PSF_PIXEL/3':dict(evidence=['shortColour','m20Thirty','m20Fifty','outerWings','affineSky'],
            nextAction='Obtain independent stellar controls across the whole field and repeat the chromatic comparison with uncertainty at fixed apertures. Preserve every DQ exclusion and distinguish repeated pairs from independent controls.'),
        'DIFFUSE_BACKGROUND/3':dict(evidence=['affineSky'],
            nextAction='Keep the local affine experiment as a sensitivity check only. Complete the original independent diffuse-structure controls and uncertainty domain.'),
    }
    changed=[]
    for row in ledger['axes']:
        if row['id'] in mapping:
            change=mapping[row['id']]
            row=dict(row,additionalEvidenceV105=change['evidence'],currentNextActionV105=change['nextAction'])
        changed.append(row)
    assert sum('additionalEvidenceV105' in row for row in changed)==2
    ledger.update(schema='BKL046_RESIDUAL_EVIDENCE_V105_ADDENDUM',previousLedgerSha256=previous_ledger['sha256'],
                  knowledgeSha256=sha256(kw).hexdigest(),additionalSourcePinsV105=pins,axes=changed)
    write(out/'rendiconto-v105.json',encoded(ledger))
    write(out/'conoscenza-v105.json',kw)
    write(out/'BKL-046-MARS-DECAM-CONOSCENZA-v6-addendum.json',addendum)
    print(json.dumps(dict(coverage=COVERAGE,mappedAxes=list(mapping),verifiedSourceArchives=len(pins))))

if __name__=='__main__':
    out=Path(sys.argv[1])
    assert sys.argv[2] in ('online','offline')
    build(out,sys.argv[2]=='online')
