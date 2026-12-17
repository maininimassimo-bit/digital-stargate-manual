from hashlib import sha256
from pathlib import Path
import sys

BASE = Path("O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208")
TEST_SHA = "9674456e7777379c8a84c5eed3ccb6e8936a3664d620f5151c41690170000c7b"


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"Fixture changed: {old}")
    return source.replace(old,new)


def splice(source,start,end,replacement):
    a=source.index(start)
    b=source.index(end,a)
    return source[:a]+replacement+source[b:]


def main(output):
    raw=(BASE/"collauda.cjs").read_bytes()
    if sha256(raw).hexdigest()!=TEST_SHA:
        raise ValueError("Reference fixture changed")
    source=raw.decode("utf-8").replace("\r\n","\n")
    source=once(source,"const readline = require('node:readline');","")
    source=once(source,"const operation = '8cafd774c62849b2f9c3193f1f82c98b';", """const protocolRoot = 'O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208';
const candidate = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/' +
    'vm-dsg-shared-candidata-python-custodia-r18-20261208';
const subjects = [
    ['fc12570cd8699e707a83ef12629399c3','487681b0ea9e84aa4cb6ba0ad51338141cb2e3fa4068cf3e267fc9b1e32c717f'],
    ['b169697263b98e8d9e698d3d957cc1bc','fab8fa8aee64ce7054b3322bb5cc48c2b2dd3b4c028806910efdc3383e2cff91'],
];""")
    source=splice(source,"const originalParent =", "const paths =", "")
    source=splice(source,"const fixtureParent =", "async function bounded", "")
    source=once(source,"async function test(mode) {","""async function test(operation,descriptorPin) {
    const data=JSON.parse(exact(path.join(candidate,'candidate-descriptor-'+operation+'.json'),descriptorPin));
    assert.equal(data.scope.operationRef,operation);
    function pinned(file) {
        const row=data.rows.find(item=>item.path===file);
        assert(row,file);
        return Buffer.from(exact(file,row.sha256),'utf8');
    }""")
    source=once(source,"const releaseSource = path.join(__dirname,'release_custody.py');",
                 "const releaseSource = path.join(protocolRoot,'release_custody.py');")
    source=once(source,"const handoff=compile(path.join(__dirname,'handoff.cjs'),handoffPin,{});",
                 "const handoff=compile(path.join(protocolRoot,'handoff.cjs'),handoffPin,{});")
    source=once(source,"compile(path.join(__dirname,'original-parent-adapter-candidate.cjs'),adapterPin",
                 "compile(path.join(protocolRoot,'original-parent-adapter-candidate.cjs'),adapterPin")
    source=once(source,"path.join(__dirname,'guardian-with-handoff.py')","path.join(protocolRoot,'guardian-with-handoff.py')")
    source=once(source,"cp.spawn(python,['-I','-B','-S','-c',code,...args],options)",
                 "cp.spawn(python,['-I','-S','-B','-c',code,...args],options)")
    source=splice(source,"        const configuredPin =","    } catch (error) {", """        const original=await bounded(startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',
            python,milestone:'BKL-051',operation,lockPin:pin,start(){
                parents++;
                const args=data.invocation.argv;
                assert.deepEqual(args.slice(0,4),['-I','-S','-B','-c']);
                assert.equal(data.invocation.executable,python);
                return spawn(args[4],args.slice(5),{windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']});
            }}));
        assert.equal(parents,1);
        assert.equal(original.child,children[1].child);
        const {OriginalParentChannel}=compile(data.modules.channel,data.rows.find(r=>r.path===data.modules.channel).sha256,
                                             {'node:vm':vm});
        const parser=compile(data.modules.parser,data.rows.find(r=>r.path===data.modules.parser).sha256,
                             {'node:vm':vm}).makeParser(pinned,crypto);
        const channel=new OriginalParentChannel(original.child,data.scope,parser);
        for(const sequence of [1,2]){
            const response=await bounded(channel.request('status'));
            assert.equal(response.sequence,sequence);
            assert.equal(response.result.state,'AWAIT_ORIGINAL_PREPARATION');
            assert.equal(response.result.prepareAttempted,false);
            assert.equal(response.parentExit0Eligible,false);
        }
        assert.equal(channel.child,original.child);
        assert.equal(channel.commands.length,2);
        assert.equal(probe('free'),false);
        assert(fs.existsSync(path.join(state,'active.json')));
        assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
        return {operation,descriptorPin,verifiedStartupHandoff:true,originalBootstrapInvoked:true,statusFrames:2,
            productionPrepareSent:false,nativeStartSent:false,isolatedReservationRetained:true};
""")
    source=once(source,
        "        for(const {child} of children) if(child.exitCode===null && child.signalCode===null) child.stdin.end();",
        """        for(const [index,{child}] of children.entries()){
            if(child.exitCode!==null || child.signalCode!==null) continue;
            if(index===0) child.stdin.end();
            else child.kill();
        }""")
    source=once(source,"    for(const mode of ['alive','lost-guardian','wrong-lock']) checks.push(await test(mode));",
                 "    for(const [operation,pin] of subjects) checks.push(await test(operation,pin));")
    source=once(source,"BKL046_API_PROBE_R4_R18_ORIGINAL_CUSTODY_HANDOFF_NTFS_V1",
                 "BKL046_API_PROBE_R4_R18_BOOTSTRAP_STARTUP_NTFS_V1")
    Path(output).write_bytes(source.encode("utf-8"))


if __name__=="__main__":
    main(sys.argv[1])
