"""Exercise the XSPD custody bridge on the pinned local Windows named pipe."""
from hashlib import sha256
from pathlib import Path
import sys

SRC=Path("O:/BKL046-MARS-ZTF-XSPD-Pipe-Supervisore-20261207")

def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw

def once(raw,a,b):
    if raw.count(a)!=1:
        raise ValueError(f"Source anchor differs: {a}")
    return raw.replace(a,b)

root=Path(sys.argv[1])
root.mkdir()
for name,pin in {
    "esporta.js":"8b6bfab3521b7d344e94be9315160b0627c41ab7470e92e2407a90bf4fcbc3a3",
    "profilo.js":"527aef721ce20158bd3cc0a89292a2d2f8f3a0b0ba75456a9cb5c4dbeeA0d85d".lower(),
    "verifica.py":"a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078",
}.items():
    (root/name).write_bytes(read(SRC/name,pin))
js=read(SRC/"ponte.cjs","d494b454febd71ac1363ccc73ed7582841ffeba2a05a447f433773796dd32d4e").decode().replace("\r\n","\n")
js=once(js,"const [directory,mode]=process.argv.slice(2);",
        'const [directory,mode,endpoint]=process.argv.slice(2);\n'
        'const pipe=fs.openSync(endpoint,"r+");')
begin=js.index("function rpc(")
end=js.index("const supervisor=",begin)
js=js[:begin]+r'''
function readN(size){
    const data=Buffer.alloc(size);
    for(let offset=0;offset<size;){
        const count=fs.readSync(pipe,data,offset,size-offset,null);
        if(count===0) throw Error("XSPD_TEST_PIPE");
        offset+=count;
    }
    return data.toString("ascii");
}
function rpc(name,data){
    const outbound=Buffer.from(JSON.stringify({name,...data}),"ascii");
    if(outbound.length>4096 || fs.writeSync(pipe,outbound)!==outbound.length) throw Error("XSPD_TEST_FRAME");
    const header=readN(4);
    if(!/^[a-f0-9]{4}$/.test(header)) throw Error("XSPD_TEST_HEADER");
    const count=parseInt(header,16);
    if(count<1 || count>4092) throw Error("XSPD_TEST_REPLY_SIZE");
    const reply=JSON.parse(readN(count));
    if(reply.error) throw Error(reply.error);
    return reply.result;
}
'''+js[end:]
js=once(js,'rpc("done",{status,accepted});','try{rpc("done",{status,accepted});}finally{fs.closeSync(pipe);}')
(root/"ponte.cjs").write_bytes(js.encode())

py=read(SRC/"collauda.py","92ff542606aeafe52fd78454bc2ac24ebcBF569ff364cba255edAd9c607966ac".lower()).decode().replace("\r\n","\n")
py=once(py,'O=HERE.parent','O=Path("O:/")')
py=once(py,"from base64 import b64decode","from base64 import b64decode\nimport ctypes as ct\nfrom ctypes import wintypes as w")
py=once(py,'def exercise(mode, node):', '''
LocalPipe=load(O/"BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
    "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d")["LocalPipe"]
r4=load(O/"BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206/fonte_r4.py",
    "51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08")
kernel=r4["kernel"]
peer_id=kernel.GetNamedPipeClientProcessId
peer_id.argtypes=(w.HANDLE,ct.POINTER(w.ULONG))
peer_id.restype=w.BOOL


def pin_process(process):
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    if not kernel.GetProcessTimes(int(process._handle),*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    return r4["ProcessWitness"](process.pid,creation,session.value)


def assert_peer(connection, identity):
    identity.check()
    observed=w.ULONG()
    if not peer_id(connection.fileno(),ct.byref(observed)) or observed.value!=identity.pid:
        raise ValueError("XSPD_NAMED_PIPE_PEER")
    return True


def exercise(mode, node):'''.strip("\n"))
py=once(py,'''        witness=subprocess.Popen([node,str(HERE/"ponte.cjs"),str(root),mode],stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)''',r'''
        endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
        listener=LocalPipe(endpoint)
        listener.begin_accept()
        witness=subprocess.Popen([node,str(HERE/"ponte.cjs"),str(root),mode,endpoint],
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        identity=pin_process(witness)
        connection=listener.accept(5)'''.strip("\n"))
py=once(py,'assert_live=lambda _:witness.poll() is None,','assert_live=lambda _:assert_peer(connection,identity),')
py=once(py,'live=lambda _:witness.poll() is None,verifier=verifier,',
           'live=lambda _:assert_peer(connection,identity),verifier=verifier,')
py=once(py,'''                payload=witness.stdout.readline(8193)
                assert 0<len(payload)<=8192 and payload.endswith(b"\\n")
                row=json.loads(payload)''',
'''                assert_peer(connection,identity)
                if not connection.poll(5):
                    raise TimeoutError("XSPD_NAMED_PIPE_RECEIVE")
                payload=connection.recv_bytes(4096)
                assert_peer(connection,identity)
                row=json.loads(payload)''')
py=once(py,'''                witness.stdin.write(json.dumps(reply).encode()+b"\\n")
                witness.stdin.flush()''',
'''                assert_peer(connection,identity)
                response=json.dumps(reply,ensure_ascii=True,separators=(",",":")).encode("ascii")
                connection.send_bytes(f"{len(response):04x}".encode("ascii")+response)''')
py=once(py,'''            witness.stdin.close()
            witness.stdout.close()
            owner.release_original(lambda _ : witness.returncode==0)''',
'''            owner.release_original(lambda _ : witness.returncode==0 and
                                   kernel.WaitForSingleObject(identity.handle,0)==0)
            identity.close()
            listener.close()''')
py=once(py,'if __name__=="__main__":',r'''
def wrong_peer(node):
    address=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    with LocalPipe(address) as listener:
        listener.begin_accept()
        expected=subprocess.Popen([node,"-e","setTimeout(()=>{},10000)"],
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        actual=subprocess.Popen([node,"-e",
                "const s=require('node:net').createConnection(process.argv[1]);s.on('error',()=>{});",address],
                creationflags=subprocess.CREATE_NO_WINDOW)
        identity=pin_process(expected)
        try:
            connection=listener.accept(5)
            try:
                assert_peer(connection,identity)
            except ValueError as exc:
                assert str(exc)=="XSPD_NAMED_PIPE_PEER"
            else:
                raise ValueError("Foreign peer received access")
        finally:
            identity.close()
            for witness in (expected,actual):
                if witness.poll() is None:
                    witness.kill()
                witness.wait(timeout=5)
    return dict(case="foreignPeer",status="XSPD_NAMED_PIPE_PEER",verified=0,releasedAfterExit=False)


if __name__=="__main__":'''.strip("\n"))
py=once(py,'case'+'s=[exercise(mode,sys.argv[1]) for mode in ("ordinary","qeDrift","changedBeforeCustody")],',
           'cases=[exercise(mode,sys.argv[1]) for mode in ("ordinary","qeDrift","changedBeforeCustody")]+[wrong_peer(sys.argv[1])],'
           'localNamedPipe=True,kernelPeerIdentityChecked=True,')
(root/"collauda.py").write_bytes(py.encode())
