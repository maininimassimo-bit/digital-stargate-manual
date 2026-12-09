'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');

const workspace=path.dirname(__dirname);
const commonCandidate=path.join(workspace,'BKL046-051-Common-F06-Custody-Rebind-20261209');
const commonBuilder=path.join(workspace,'BKL051-F06-PREPARE-Durata-Intera-20261209','prepara-current.cjs');
const ingress=path.join(workspace,'BKL051-F06-Soggetto-Node-Python-20261209','ingresso.cjs');
const mandateCheck=path.join(workspace,'BKL051-F06-Verifica-Mandato-20261209','verifica.cjs');
const runtimePin='b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const authorityPin='854434619113780fedf52d38c7b8ecedc92ef876e5376ca827d6365282936e4e';
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const canon=value=>value!==null&&typeof value==='object'?'{'+Object.keys(value).sort()
    .map(key=>JSON.stringify(key)+':'+canon(value[key])).join(',')+'}':JSON.stringify(value);
const canonicalPath=value=>path.win32.normalize(value).toLowerCase();

function exact(file,expected,max=1048576) {
    const absolute=path.resolve(file),info=fs.lstatSync(absolute);
    assert(info.isFile()&&info.nlink===1&&info.size>0&&info.size<=max,'F06_DESCRIPTOR_INPUT_TYPE');
    const bytes=fs.readFileSync(absolute),pin=sha(bytes);
    assert(bytes.length===info.size&&(!expected||pin===expected),'F06_DESCRIPTOR_INPUT_PIN');
    return {bytes,record:{path:absolute,sha256:pin}};
}

function compose(input,report,options) {
    const {stage,subjectSha256,trustSha256,arb,rq,owner,plan,approval,commonDirectory,commonTrustSha256,commonSubjectSha256,session}=input;
    const {launcher,parent,fixtureOnly}=options;
    assert(Number.isSafeInteger(session)&&session>0,'F06_DESCRIPTOR_SESSION');
    assert(report.signatureAndScopeVerified===true&&report.subjectSha256===subjectSha256&&report.trustSha256===trustSha256&&
        report.compiled.budgetSeconds===240&&!report.admissionRequested,'F06_DESCRIPTOR_MANDATE');
    assert(Date.now()+240000<=report.expiresAtMs,'F06_DESCRIPTOR_MANDATE_WINDOW');
    const subjectFile=path.join(stage,'review-subject.json');
    const subject=JSON.parse(exact(subjectFile,subjectSha256).bytes);
    const boot=subject.bootstrapBinding;
    const packagePath=path.join(stage,'package');
    const bootstrap=exact(path.join(packagePath,'bootstrap.py'),boot.bootstrapSourceSha256).record;
    const manifest=exact(path.join(packagePath,'bootstrap-manifest.json'),boot.bootstrapManifestSha256).record;
    exact(process.execPath,runtimePin,167772160);
    exact(boot.pythonExecutable,boot.pythonExecutableSha256,16777216);
    const entry=cp.execFileSync(boot.pythonExecutable,['-I','-S','-B','-c',
        'import ast,pathlib,sys; source=ast.parse(pathlib.Path(sys.argv[1]).read_bytes()); '
        + 'sys.stdout.buffer.write(next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign) '
        + 'and [t.id for t in n.targets]==["ENTRY"]).encode("ascii"))',bootstrap.path],{timeout:10000});
    assert.equal(sha(entry),boot.bootstrapEntrySha256,'F06_DESCRIPTOR_BOOTSTRAP_ENTRY');
    const commonTrust=exact(path.join(commonDirectory,'COMMON-TRUST.json'),commonTrustSha256,65536).record;
    exact(commonBuilder,'0ca7ae3d11cb056a3b49da6346dfe207b657545f4e63c5d8c9f6c3a03c19dca1');
    const common=require(commonBuilder).assemble({candidate:commonCandidate,authorityDirectory:commonDirectory,
        attestedTrustSha256:commonTrustSha256,f06SubjectFile:subjectFile,attestedF06SubjectSha256:subjectSha256,
        attestedCommonSubjectSha256:commonSubjectSha256});
    if (!fixtureOnly) {
        exact(path.join(launcher,'binding-comune.cjs'),subject.launcherMembersSha256['binding-comune.cjs']);
        const {verifyInstalled}=require(exact(path.join(launcher,'coordinator-binding.cjs'),
            subject.launcherMembersSha256['coordinator-binding.cjs']).record.path);
        verifyInstalled({fs,crypto,subjectSha256,commonAuthority:{trustRaw:exact(commonTrust.path,commonTrustSha256,65536).bytes,
            trustedTrustSha256:commonTrustSha256,trustedSubjectSha256:commonSubjectSha256,
            trustedCurrentSha256:common.summary.currentSha256}});
        const installedPolicy=cp.execFileSync(boot.pythonExecutable,['-I','-S','-B','-c',
            'import sys,winreg; p=r"SOFTWARE\DigitalStarGate\PixInsight\R4"; '
            + 'k=winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,p,0,winreg.KEY_QUERY_VALUE|winreg.KEY_WOW64_64KEY); '
            + 's,t=winreg.QueryValueEx(k,"RegistryIdentity"); k.Close(); '
            + 'sys.exit(1) if t!=winreg.REG_SZ else sys.stdout.buffer.write(s.encode("utf-8"))'],{timeout:10000});
        assert(installedPolicy.equals(common.machinePolicy),'F06_DESCRIPTOR_MACHINE_POLICY');
    }
    const trust=exact(path.join(stage,'TRUST.json'),trustSha256,65536);
    const verifier=exact(path.join(launcher,'authority.cjs'),authorityPin,65536);
    const checkedFiles={plan:exact(plan,report.planSha256).record,approval:exact(approval,report.approvalSha256).record,
        arb:exact(arb,report.arbSha256,65536).record,rq:exact(rq,report.rqSha256,65536).record,
        owner:exact(owner,report.ownerSha256,65536).record};
    const policyFile=path.join(stage,'..','STAGED-FOR-REVIEW.json');
    const policy=JSON.parse(exact(policyFile,undefined,65536).bytes).report;
    const expectedLedger=policy.ledger;
    const {readBoundPolicy,assertLedger}=require(exact(path.join(launcher,'deployment-binding.cjs'),
        subject.launcherMembersSha256['deployment-binding.cjs']).record.path);
    const ledger=readBoundPolicy(JSON.parse(fs.readFileSync(manifest.path)),{trust:trust.bytes,verifier:verifier.bytes,
        trustSha256,grantLedger:expectedLedger});
    assertLedger(ledger);
    const grantFile=path.join(ledger.path,report.ownerSha256+'.json');
    assert(!fs.existsSync(grantFile),'F06_DESCRIPTOR_GRANT_USED');
    const parentDir=path.resolve(parent);
    assert(/^O:\\/i.test(parentDir)&&canonicalPath(fs.realpathSync.native(parentDir))===canonicalPath(parentDir),'F06_DESCRIPTOR_PHYSICAL_PARENT');
    const out=fs.mkdtempSync(path.join(parentDir,'F06-avvio-'));
    const write=(name,raw)=>{
        const file=path.join(out,name);
        fs.writeFileSync(file,raw,{flag:'wx'});
        return exact(file,sha(raw)).record;
    };
    const execution=path.join(out,'execution');
    fs.mkdirSync(execution);
    const manifestPin=exact(path.join(launcher,'launcher-manifest.json'),undefined,65536).record.sha256;
    const launcherConfig=write('launcher-ingress.json',Buffer.from(canon({directory:launcher,bootstrapBinding:boot,subjectSha256,
        launcherManifestSha256:manifestPin,loaderSha256:subject.launcherMembersSha256['pinned-loader.cjs'],
        protocol:'DSG_BKL051_F06_LAUNCHER_INGRESS_V1'})));
    const descriptor=write('run-ingress.json',Buffer.from(canon({protocol:'DSG_BKL051_F06_RUN_INGRESS_V1',
        ...checkedFiles,bootstrap,bootstrapEntry:write('bootstrap-entry.py',entry),budgetSeconds:240,
        manifest,commonTrust,commonSubjectSha256,commonCurrentSha256:common.summary.currentSha256,execution,
        grantLedger:ledger.path,nativeDiagnostic:path.join(execution,'diagnostic.json'),nodeSha256:runtimePin,
        session,subjectSha256,trust:trust.record,verifier:verifier.record})));
    exact(ingress,'584dec3e5f8e0f6761d47542622259445fc6360e13f4eb3d455d306f6e8bdf50');
    const checked=require(ingress).openReviewedLauncher({descriptorPath:launcherConfig.path,descriptorSha256:launcherConfig.sha256});
    assert.equal(checked.subjectSha256,subjectSha256);
    const parser=exact(path.join(launcher,'run-entry.cjs'),subject.launcherMembersSha256['run-entry.cjs']).record.path;
    const decoded=require(parser).loadRun(descriptor,boot,subjectSha256);
    assert.equal(decoded.deployment.prepare.planSha256,report.planSha256);
    assert.equal(decoded.deployment.prepare.budgetSeconds,240);
    assert.deepEqual(fs.readdirSync(execution),[]);
    const result={protocol:'DSG_BKL051_F06_DESCRIPTORS_VERIFIED_V1',subjectSha256,commonSubjectSha256,
        launcherConfig,descriptor,fixtureOnly,preflightStarted:false,admissionRequested:false,pixInsightStarted:false};
    write('DESCRIPTORS-VERIFIED.json',Buffer.from(canon(result)));
    return result;
}

function main() {
    const [file,digest,...extra]=process.argv.slice(2);
    assert(file&&/^[a-f0-9]{64}$/.test(digest)&&!extra.length,'F06_DESCRIPTOR_ARGUMENTS');
    const input=JSON.parse(exact(file,digest,65536).bytes);
    const {stage,subjectSha256,trustSha256,arb,rq,owner,plan,approval}=input;
    exact(mandateCheck,'4a831e03ff348c6e00b8fec0d28e77bea5f70da1171fa8f4e540d235132b6017');
    const report=JSON.parse(cp.execFileSync(process.execPath,[mandateCheck,stage,subjectSha256,trustSha256,arb,rq,owner,plan,approval],
        {encoding:'utf8',timeout:30000}));
    console.log(JSON.stringify(compose(input,report,{launcher:path.join(stage,'launcher'),parent:path.dirname(stage),fixtureOnly:false})));
}

module.exports={composeFixture:(input,report,launcher,parent)=>{
    assert(/^C:\\/i.test(path.resolve(input.stage)),'F06_DESCRIPTOR_FIXTURE_STAGE');
    return compose(input,report,{launcher,parent,fixtureOnly:true});
}};
if(require.main===module) {
    try {main();} catch (error) {console.error(error.message);process.exitCode=1;}
}
