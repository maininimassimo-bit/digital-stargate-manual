from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).parent
BOOT=Path("O:/BKL046-API-probe-R4-Bootstrap-Custodia-R18-20261208")
PREP=Path("O:/BKL046-API-probe-R4-Prepare-Launcher-20261208")


def exact(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Fixture changed: {path}")
    return raw.decode("utf-8").replace("\r\n","\n")


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"Unexpected fixture layout: {old}")
    return source.replace(old,new)


def main():
    source=exact(BOOT/"collauda.cjs","8b79b8f80986d8bb813f515cf2e220d2a2dc4de612c6101369c15d930adc6fad")
    old=exact(PREP/"collauda.cjs","cc8f2bcc3f1f3a57bbce455448e6498c451e311998785616cdce1069db3ccb39")
    checks=old[old.index("  const root = path.join(folder, 'native-api-probe-operations',"):old.index("  return {descriptorScope:")]
    checks=once(checks,"const reservation = custody.coordinationRecord.reservation;",
                "const reservation = original.identity.launchCustody.reservation;")
    checks=once(checks,"assert.equal(hash(staticFiles.get(common + '/' + leaf)), row.sha256);",
                "assert.equal(hash(fs.readFileSync(path.join(path.dirname(common),leaf))), row.sha256);")
    checks=once(checks,"path.resolve(common, leaf)","path.resolve(path.dirname(common), leaf)")
    checks=once(checks,"assert.equal(channel.child,child);","assert.equal(channel.child,original.child);")
    checks=once(checks,"  const files = fs.readdirSync(root);","  const files = fs.readdirSync(root);\n  assert.equal(files.length,78);")

    wrapper=exact(PREP/"padre-prova.py","c9de0f0e2df0df75cd10507cf8dd629e7337184a8adc24ba0453390ecfdaa220")
    (ROOT/"padre-prova.py").write_bytes(wrapper.encode("utf-8"))
    wrapper_sha=sha256(wrapper.encode("utf-8")).hexdigest()
    source=once(source, 'state.parent.name.startswith("DSG-protocol-")','state.parent.name.startswith("DSG-custody-")')
    source=once(source,"async function test(operation,descriptorPin) {","async function test(operation,descriptorPin, mode) {")
    source=once(source,"    const folder = fs.mkdtempSync(path.join(__dirname,'DSG-protocol-'));\n    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(__dirname));",
        """    const work='O:/dsg-shared-runtime-v3';
    const folder=fs.mkdtempSync(path.join(work,'DSG-custody-'));
    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(work));
    fs.mkdirSync(path.join(folder,'native-api-probe-operations'));""")
    source=once(source,"        child.stderr.on('data',d=>{item.errors+=d.toString()});",
        """        child.stderr.on('data',d=>{
            item.errors+=d.toString();
            if (process.env.DSG_FIXTURE_DIAGNOSTICS==='1') process.stderr.write(d);
        });""")
    source=once(source,"                return spawn(args[4],args.slice(5),{windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']});",
        """                const fixture=path.join(__dirname,'padre-prova.py');
                exact(fixture,'__WRAPPER__');
                return spawn('import runpy; runpy.run_path(__import__("sys").argv.pop(1),run_name="__main__")',
                             [fixture,folder,...args.slice(4)],{windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe'],
                             env:{...process.env,DSG_FIXTURE_ENTRY_SHA256:hash(args[4])}});""".replace("__WRAPPER__",wrapper_sha))
    begin=source.index("        for(const sequence of [1,2])")
    end=source.index("    } catch (error) {",begin)
    snippet="""        const initial=await bounded(channel.request('status'));
        assert.equal(initial.result.state,'AWAIT_ORIGINAL_PREPARATION');
        assert.equal(initial.result.prepareAttempted,false);
        const activePath=path.join(state,'active.json');
        if (mode==='changed'){
            const active=JSON.parse(fs.readFileSync(activePath));
            active.coordinatorPid+=1;
            fs.writeFileSync(activePath,JSON.stringify(active));
        }
        let response=await channel.request('prepare',null,{timeoutMilliseconds:1});
        assert.equal(response.status,'WAIT_SAME_ORIGINAL_RESPONSE');
        const deadline=Date.now()+(mode==='changed' ? 30000 : 600000);
        if(mode==='changed'){
            while(!children[1].errors.includes('OWN_ADMISSION_HANDOFF_CHANGED') && Date.now()<deadline){
                response=await channel.waitResponse({timeoutMilliseconds:500});
                assert.equal(response.status,'WAIT_SAME_ORIGINAL_RESPONSE');
            }
            assert(children[1].errors.includes('OWN_ADMISSION_HANDOFF_CHANGED'),children[1].errors);
            const root=path.join(folder,'native-api-probe-operations',operation);
            assert(!fs.existsSync(root));
            assert(fs.existsSync(activePath));
            assert.equal(channel.commands.length,2);
            assert.equal(probe('free'),false);
            return {operation,descriptorPin,changedBindingRejected:true,outputDirectoryAbsent:true,
                isolatedReservationRetained:true,nativeStartSent:false};
        }
        while(response.status==='WAIT_SAME_ORIGINAL_RESPONSE' && Date.now()<deadline){
            response=await channel.waitResponse({timeoutMilliseconds:5000});
            if(children[1].errors.includes('COMPLETE_HEADER_PARENT_RETAINED_NO_RETRY')) throw Error(children[1].errors);
        }
        assert.equal(response.command,'prepare');
        assert.equal(response.sequence,2);
        assert.equal(response.result.state,'PREPARED');
        assert.equal(response.result.prepareAttempted,true);
        assert.equal(response.result.startAttempted,false);
        assert.equal(response.parentExit0Eligible,false);
        assert.equal(response.scientificAcceptance,false);
        assert.equal(channel.commands.length,2);
        assert.equal(channel.frames.length,2);
        assert.equal(probe('free'),false);
"""
    finish="""        return {operation,descriptorPin,verifiedStartupHandoff:true,sameOriginalPrepareAfterTimeout:true,
            preparedFiles:files.length,staticInstalledCoordinatorSourcesVerified:5,scratchLeaseRecordsVerified:3,
            scratchWriteConflictsChecked:4,isolatedReservationRetained:true,nativeStartSent:false};
"""
    source=source[:begin]+snippet+checks+finish+source[end:]
    source=once(source,"assert.equal(path.dirname(safe),fs.realpathSync(__dirname));","assert.equal(path.dirname(safe),fs.realpathSync(work));")
    source=once(source,"assert(path.basename(safe).startsWith('DSG-protocol-'));","assert(path.basename(safe).startsWith('DSG-custody-'));")
    source=once(source,"    for(const [operation,pin] of subjects) checks.push(await test(operation,pin));", """    const entry=subjects.find(([operation])=>operation===process.argv[2]) || subjects[0];
    const mode=process.argv[3] || 'positive';
    assert(['positive','changed'].includes(mode));
    checks.push(await test(entry[0],entry[1],mode));""")
    source=once(source,"BKL046_API_PROBE_R4_R18_BOOTSTRAP_STARTUP_NTFS_V1","BKL046_API_PROBE_R4_R18_BOOTSTRAP_PREPARE_NTFS_V1")
    (ROOT/"collauda.cjs").write_bytes(source.encode("utf-8"))


if __name__=="__main__":
    main()
