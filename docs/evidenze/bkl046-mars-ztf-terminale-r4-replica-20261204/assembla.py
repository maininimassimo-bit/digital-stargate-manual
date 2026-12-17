from hashlib import sha256
from pathlib import Path
import sys

STORE, TARGET = map(Path, sys.argv[1:])
CHAIN = "BKL046-MARS-ZTF-catena-integrata-20261204"
R4 = "BKL046-MARS-ZTF-R4-replica-integrata-20261204"
TERMINAL = "BKL046-MARS-ZTF-terminale-pipe-20261204"

def read(directory, leaf, pin):
    raw=(STORE/directory/leaf).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {leaf}")
    return raw.decode("utf-8")

def change(src, old, new):
    if src.count(old)!=1:
        raise ValueError(f"Unexpected seam: {old}")
    return src.replace(old,new)

def create():
    py=read(TERMINAL,"terminale.py","09878b233a35a8099e487a396e14751a434ac70ae3a3fcb61148ab74f41c20d2")
    js=read(TERMINAL,"terminale.js","0808356ec525cb334d96b9741838098d0349cd68182188af2a616436307a5d95")
    chain=read(CHAIN,"collauda.py","7a2a2ba1c00c16417a5f5c5f2b54f4abfd1be714ad6307be388a970f42cc123e")
    r4=read(R4,"collauda.py","5022f4064aff769d5fd189cabc20aac1d027341ddfe38d86bbd59f094db48c2e")
    py=change(py,'        self.assert_live()\n        return outcome','''        readback = wire({**fixed, "schema": "BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V1",
                         "receiptSha256": digest(reply)})
        need(self.publication._read()==readback, "M20_TERMINAL_RECEIPT_READ_DIFFERS")
        self.assert_live()
        return outcome''')
    js=change(js,'        return value.outcome;','''        const receiptSha256=sha256(raw);
        require(hex.test(receiptSha256),"M20_TERMINAL_JS_RECEIPT_HASH");
        live();
        channel.send(wire({...identity,schema:"BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V1",receiptSha256}));
        return value.outcome;''')
    client=read("BKL046-MARS-ZTF-consenso-M20-20261204","client.cjs",
                "c51bfc3f17af7dedb6aaf0467d061c4070134940387293f6a2f635f138d96539")
    client=change(client,'const {binding,invocation,artifacts}=JSON.parse','''const {bindM20Terminal}=require("./terminale.js");
let terminal;
const {binding,invocation,artifacts,terminalPins}=JSON.parse''')
    client=change(client,'            console.log("M20_START_CONFIRMED");\n            break;',
        '''            terminal=bindM20Terminal({...binding,field:"M20",invocation},
                mode==="foreignTerminal"?"0".repeat(64):sha256(raw),sha256,{send(value){
                    const read=JSON.parse(value).schema.endsWith("RECEIPT_READ_V1");
                    if(read&&mode==="lostTerminalRead")return;
                    pipe.write(value);
                }},()=>true);
            terminal.submit({attempted:true,modelValid:false,unexpectedModelFile:false,
                treatmentPublished:false,startOrdinal:8,endOrdinal:9,artifacts:terminalPins});
            break;
        case 4:
            terminal.accept(raw);
            break;''')
    chain=change(chain,'packed=b64encode(orion["wire"](dict(binding=binding,invocation="m20-fixture",artifacts=declared))).decode("ascii")',
       '''terminal_pins={name:dict(byteLength=pins[name][1],sha256=pins[name][2]) for name in ("before","after","console")}
        packed=b64encode(orion["wire"](dict(binding=binding,invocation="m20-fixture",artifacts=declared,
                                           terminalPins=terminal_pins))).decode("ascii")''')
    chain=change(chain,'starts.append(sha(packet))','starts.append(packet)')
    start=chain.index('                received=json.loads(publish._read())')
    end=chain.index('            expected_result=',start)
    chain=chain[:start]+'''                expected_m20={**scope,"field":"M20","invocation":"m20-fixture","pid":proc.pid,
                              "processCreationFiletime":filetime,"atlasSha256":m20["ATLAS"],"channel":"R",
                              "stage":"POST_SPFC_BEFORE_MGC","inputSha256":sha(inputs["M20"]),
                              "continuationStartSha256":sha(starts[0])}
                def acquire(active,name,claim):
                    if active!=expected_m20 or claim!=terminal_pins[name]:
                        raise ValueError("M20_TERMINAL_ARTIFACT_NOT_DECLARED")
                    data,identity=get(expected_m20,name)
                    return {"bytes":data,"identity":identity}
                reviews=dict(classification="EXPLICIT_NO_ATLAS_COVERAGE",consoleSha256=sha(console),
                             excerptSha256=sha(diagnostic),offset=console.index(diagnostic),length=len(diagnostic))
                def review_console(active, window, observed):
                    if active!=expected_m20 or window!={"startOrdinal":8,"endOrdinal":9} or observed!=console:
                        raise ValueError("M20_TERMINAL_FIXTURE_DIAGNOSTIC")
                    return None if mode=="noReview" else reviews
                def review_attested(active,window,proof,excerpt):
                    return (same_peer(binding) and active==expected_m20 and
                           window=={"startOrdinal":8,"endOrdinal":9} and proof==reviews and excerpt==diagnostic)
                exchange=terminal_exchange["TerminalExchange"](publish,expected=expected_m20,start_frame=starts[0],
                    live=lambda active:sent and active==expected_m20 and same_peer(binding),acquire=acquire,
                    review_console=review_console,verify_diagnostic=review_attested,verify_terminal=m20["verify_terminal"])
                terminal=exchange.run()
            except (ValueError,TimeoutError) as exc:
                terminal=str(exc)
'''+chain[end:]
    chain=change(chain,'expected_result={"ok":"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW","badXisf":"ZTF_XISF_TREATMENT_PIXELS",\n                             "foreignTerminal":"M20_TERMINAL_FRAME_DIFFERS"}[mode]',
                          '''expected_result={"ok":"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW","badXisf":"ZTF_XISF_TREATMENT_PIXELS",
                             "foreignTerminal":"M20_TERMINAL_CLAIM_SCOPE",
                             "lostTerminalRead":"ZTF_ORION_RECEIPT_TIMEOUT",
                             "noReview":"INCONCLUSIVE_MISSING_DIAGNOSTIC"}[mode]''')
    start=chain.index('        for key in ("receipt","continuation","client"):')
    end=chain.index('        deps=',start)
    chain=chain[:start]+'''        for key in ("receipt","continuation"):
            rel,pin=PINS[key]
            (clients/Path(rel).name).write_bytes(read(STORE/rel,pin))
        for name,pin in TERMINAL_CLIENT_PINS.items():
            (clients/name).write_bytes(read(FIXTURE_FILES/name,pin))
'''+chain[end:]
    chain=change(chain,'for mode in ("ok","badXisf","foreignTerminal")',
                 'for mode in ("ok","badXisf","foreignTerminal","noReview","lostTerminalRead")')
    script_files={"terminale.py":py,"terminale.js":js,"client.cjs":client}
    pins={name:sha256(data.encode("utf-8")).hexdigest() for name,data in script_files.items()}
    new_chain_pin=sha256(chain.encode("utf-8")).hexdigest()
    r4=change(r4,'CHAIN_PIN="7a2a2ba1c00c16417a5f5c5f2b54f4abfd1be714ad6307be388a970f42cc123e"',
                  f'CHAIN_PIN="{new_chain_pin}"\nTERMINAL_PINS={pins!r}')
    r4=change(r4,'raw=read(ROOT/"BKL046-MARS-ZTF-catena-integrata-20261204/collauda.py",CHAIN_PIN)',
                  'raw=read(HERE/"catena.py",CHAIN_PIN)')
    r4=change(r4,'    module.replica_admission=binding','''    module.FIXTURE_FILES=HERE
    module.TERMINAL_CLIENT_PINS={key:TERMINAL_PINS[key] for key in ("terminale.js","client.cjs")}
    module.terminal_exchange={"__name__":"m20_terminal_exchange"}
    exec(compile(read(HERE/"terminale.py",TERMINAL_PINS["terminale.py"]),"m20-terminal","exec"),
         module.terminal_exchange)
    module.replica_admission=binding''')
    r4=change(r4,'("foreignTerminal","foreignTerminal",False),("nonZeroExit","ok",True)):',
                 '''("foreignTerminal","foreignTerminal",False),("diagnosticMissing","noReview",False),
                                       ("receiptReadMissing","lostTerminalRead",False),("nonZeroExit","ok",True)):''')
    r4=change(r4,'                nativeExecutions=0,canonicalAdmissionRequested=False,scientificClosures=0)',
                 '                actualTerminalFramingAndReadback=True,nativeExecutions=0,canonicalAdmissionRequested=False,scientificClosures=0)')
    TARGET.mkdir()
    for name,data in {**script_files,"catena.py":chain,"collauda.py":r4}.items():
        raw=data.encode("utf-8")
        path=TARGET/name
        with path.open("xb") as stream:
            stream.write(raw)
        if path.read_bytes()!=raw:
            raise ValueError(f"Readback differs for {name}")

if __name__=="__main__":
    create()
