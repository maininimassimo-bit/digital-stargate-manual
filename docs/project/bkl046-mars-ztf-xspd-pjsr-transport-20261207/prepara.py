"""Join the native-style XSPD frames to the existing PJSR pipe reader."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
O=Path("O:/")
BASE=O/"BKL046-MARS-ZTF-XSPD-NamedPipe-20261207"
CANDIDATE=O/"BKL046-MARS-ZTF-SPFC-Profilo-Catena-v7-20261207/candidata"


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(text,before,after):
    if text.count(before)!=1:
        raise ValueError(f"Source anchor differs: {before!r}")
    return text.replace(before,after)


root=Path(sys.argv[1])
read(BASE/"prepara.py","14175e89bbe7504541e665ef22a828ea0e3a3780e9c0d81768b76752e8137b9e")
saved=sys.argv
try:
    sys.argv=[str(BASE/"prepara.py"),str(root)]
    runpy.run_path(str(BASE/"prepara.py"))
finally:
    sys.argv=saved
(root/"trasporto.js").write_bytes((HERE/"trasporto.js").read_bytes())
(root/"bundle-pjsr.js").write_bytes(read(CANDIDATE/"bundle-pjsr.js",
    "6cef69a1bf4179ea54807d35599328cb0f8c14dd771792d69f663fd181db67f4"))
js=(root/"ponte.cjs").read_text(encoding="utf-8")
js=once(js,'const pipe=fs.openSync(endpoint,"r+");','''
const vm=require("node:vm");
const {bindZtfXspdSupervisor}=require("./trasporto.js");
class SandboxFile {
    openForReadWrite(name){this.fd=fs.openSync(name,"r+");}
    read(type,size){
        assert.equal(type,1);
        const data=Buffer.alloc(size);
        for(let offset=0;offset<size;){
            const count=fs.readSync(this.fd,data,offset,size-offset,null);
            if(count===0) return data.subarray(0,offset);
            offset+=count;
        }
        return data;
    }
    write(data){assert.equal(fs.writeSync(this.fd,data),data.length);}
    flush(){}
    close(){fs.closeSync(this.fd);}
}
const pjsr=vm.createContext({File:SandboxFile,DataType_ByteArray:1,
    ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
vm.runInContext(fs.readFileSync(path.join(__dirname,"bundle-pjsr.js"),"utf8"),pjsr);
const openLocalPipe=pjsr.MarsZtfComponents.openLocalPipe;'''.strip("\n"))
a=js.index("function readN(")
b=js.index("const adapter=bindZtfSpectralExports(",a)
js=js[:a]+'''const channel=bindZtfXspdSupervisor(endpoint,openLocalPipe,()=>true);
const supervisor=channel.supervisor;
'''+js[b:]
js=once(js,'try{rpc("done",{status,accepted});}finally{fs.closeSync(pipe);}', '''
channel.close();
process.stdout.write(JSON.stringify({status,accepted})+"\\n");'''.strip("\n"))
(root/"ponte.cjs").write_bytes(js.encode())

py=(root/"collauda.py").read_text(encoding="utf-8")
py=once(py,'creationflags=subprocess.CREATE_NO_WINDOW)\n        identity=pin_process(witness)',
        'stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)\n        identity=pin_process(witness)')
py=once(py,'            for _ in range(7):','            for _ in range(6):')
old='''                    else:
                        assert action=="done" and row["accepted"]==list(locked)
                        finish=row["status"]
                        try:
                            owner.release_original(lambda _:witness.poll()==0)
                        except ValueError as exc:
                            assert str(exc)=="DECAM_ARTIFACT_EXIT_UNPROVEN"
                        else:
                            raise ValueError("Early custody release")
                        result=True'''
py=once(py,old,'''                    else:
                        raise ValueError("Unexpected XSPD operation")''')
py=once(py,'''                if finish is not None:
                    break
            assert witness.wait(timeout=10)==0''','''                try:
                    owner.release_original(lambda _:witness.poll()==0)
                except ValueError as exc:
                    assert str(exc)=="DECAM_ARTIFACT_EXIT_UNPROVEN"
                else:
                    raise ValueError("Early custody release")
                if "error" in reply:
                    break
            assert witness.wait(timeout=10)==0
            verdict=json.loads(witness.stdout.read())
            assert verdict["accepted"]==list(locked)
            finish=verdict["status"]''')
py=once(py,"            identity.close()\n            listener.close()","            witness.stdout.close()\n            identity.close()\n            listener.close()")
py=once(py,"localNamedPipe=True,kernelPeerIdentityChecked=True,",
        "localNamedPipe=True,kernelPeerIdentityChecked=True,exactPjsrReader=True,pjsrFileApiSimulated=True,")
(root/"collauda.py").write_bytes(py.encode())
