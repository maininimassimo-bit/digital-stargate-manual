from hashlib import sha256
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"BKL046-N11B-Drizzle-stage-nativo-R4-20261204"
PINS = {
    "cattura.js":"ff8bd356cf80e654f713b9f5f7ba633e15e114b0941f2c728bdda8accae46ea9",
    "prepara.py":"4ecd75def013fe0371b93ddc974ee5ce7afd036771e44458d896a0088395a43d",
    "simula.cjs":sys.argv[1],
}


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"N11B_STARTUP_EDIT:{old[:60]}")
    return source.replace(old,new)


def checked(name):
    raw=(OLD/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"N11B_STARTUP_DEPENDENCY:{name}")
    return raw.decode("utf-8").replace("\r\n","\n")


def body(source):
    source="#engine v8\n"+source
    source=once(source,
        '    if (!File.exists(files.ticket))\n        throw Error("WITNESS_TICKET_MISSING");\n',
        '')
    source=once(source,'    const ticket = object(files.ticket);',r"""
    const activation = plan.activation;
    check(CoreApplication.versionBuild === plan.build && plan.build === 1719,
          "WITNESS_PLAN");
    check(keys(activation,["reservation","activeSha256","originalSha256"]) &&
          /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(activation.reservation) &&
          activation.reservation !== "fe07f35f-ab77-430a-87b7-a529f2187768" &&
          /^[0-9a-f]{64}$/.test(activation.activeSha256) &&
          /^[0-9a-f]{64}$/.test(activation.originalSha256), "WITNESS_ACTIVATION_SCOPE");

    function waitingGate() {
        const base = files.state + "/";
        const activePath = base + "active.json";
        const originalPath = base + activation.reservation + "-original.json";
        const acquiredPath = base + activation.reservation + "-acquired.json";
        check(File.exists(activePath) && File.exists(originalPath) && File.exists(acquiredPath) &&
              !File.exists(base + activation.reservation + "-released.json") &&
              digest(activePath) === activation.activeSha256 && digest(acquiredPath) === activation.activeSha256 &&
              digest(originalPath) === activation.originalSha256,"WITNESS_WAIT_REGISTRY");
        const active = object(activePath);
        check(active.operation === operationId && active.milestone === "BKL-046" &&
              active.protocol === "DSG_PI_SERIAL_V1" && active.reservation === activation.reservation,
              "WITNESS_WAIT_RESERVATION");
    }

    waitingGate();
    console.writeln("DSG_N11B_WAIT " + activation.reservation + " " + digest(files.entry));
    console.flush();
    const waiting = new ElapsedTime;
    while (!File.exists(files.ticket)) {
        check(waiting.value < 15,"WITNESS_TICKET_TIMEOUT");
        waitingGate();
        CoreApplication.processEvents();
        System.msleep(100);
    }
    check(waiting.value < 15,"WITNESS_TICKET_TIMEOUT");
    waitingGate();
    const ticket = object(files.ticket);""".lstrip("\n"))
    source=once(source,'    const owner = ticket.originalParent;',r"""    const owner = ticket.originalParent;
    check(bind.reservation === activation.reservation && ticket.activeSha256 === activation.activeSha256 &&
          ticket.originalSha256 === activation.originalSha256, "WITNESS_ACTIVATION_TICKET");""")
    source=once(source,'''    }));
})();''',r"""    }));
    gate();
    console.writeln("DSG_N11B_DONE " + bind.reservation + " " + bind.entrySha256 + " " + digest(plan.output));
    console.flush();
})();""")
    return source


def prepare(source):
    source=once(source,"libraries, *, test_only):","libraries, *, test_only, activation):")
    source=once(source,'    q["read"](manifest,ref["R4_MANIFEST"])',r"""    q["read"](manifest,ref["R4_MANIFEST"])
    import re
    from uuid import UUID
    need(type(activation) is dict and set(activation)=={"reservation","activeSha256","originalSha256"}
         and type(activation["reservation"]) is str and re.fullmatch(r"[a-f0-9-]{36}",activation["reservation"])
         and str(UUID(activation["reservation"]))==activation["reservation"]
         and UUID(activation["reservation"]).version==4 and activation["reservation"]!=adapter["MARS_V12"]
         and all(type(activation[key]) is str and re.fullmatch(r"[0-9a-f]{64}",activation[key])
                 for key in ("activeSha256","originalSha256")), "PACKAGE_ACTIVATION_SCOPE")""")
    source=once(source,'plan = dict(build=BUILD,operation=adapter["OPERATION"],operations=operations,assets=g_staged|d_staged,',
                       'plan = dict(build=BUILD,operation=adapter["OPERATION"],activation=activation,operations=operations,assets=g_staged|d_staged,')
    source=once(source,"    plan,catalog = prepare(stage,pinned_manifest,state,libraries,test_only=True)\n    state.mkdir()\n","")
    source=once(source,'    for leaf,raw in (("active.json",active)',r"""    activation = dict(reservation=frame["reservation"],activeSha256=frame["activeSha256"],
                      originalSha256=frame["originalSha256"])
    plan,catalog = prepare(stage,pinned_manifest,state,libraries,test_only=True,activation=activation)
    state.mkdir()
    for leaf,raw in (("active.json",active)""")
    source=once(source,'    rejects=("absentTicket","wrongTicketMode","oldReservation","alteredEntry","changedOriginals",',
                       '    rejects=("absentTicket","ticketAtDeadline","registryChangedWhileWaiting","wrongTicketMode","oldReservation","alteredEntry","changedOriginals",')
    source=once(source,'for scenario in (*rejects,"success"):', 'for scenario in (*rejects,"ticketDelayed","success"):')
    source=once(source,'        raw = (stage/"receipt.json").read_bytes()',
                       '            if scenario=="ticketDelayed": (stage/"receipt.json").unlink()\n        raw = (stage/"receipt.json").read_bytes()')
    source=once(source,'classified=adapter["numeric"](format_probe,issue["binding"],q,numeric,np)',
                       'classified=adapter["numeric"](format_probe,issue["binding"],q,numeric,np)')
    source=once(source,'libraries,test_only=False)','libraries,test_only=False,activation=plan["activation"])')
    source=once(source,'scenarioCount=len(rejects)+1','scenarioCount=len(rejects)+2')
    source=once(source,'simulatedIntegrations=8,','simulatedIntegrations=16,')
    source=once(source,'nativeCandidateRenderedWithoutTicket=True,',
                       'nativeCandidateRenderedWithoutTicket=True,waitBoundSeconds=15,terminalMarkerReread=True,')
    return source


def simulator(source):
    source=once(source,'absentTicket: "WITNESS_TICKET_MISSING",','''absentTicket: "WITNESS_TICKET_TIMEOUT",
    ticketAtDeadline: "WITNESS_TICKET_TIMEOUT",
    registryChangedWhileWaiting: "WITNESS_WAIT_REGISTRY",''')
    source=once(source,'otherFiletimeWithPinnedBytes: "WITNESS_R4_IDENTITY"',
                       'otherFiletimeWithPinnedBytes: "WITNESS_WAIT_REGISTRY"')
    source=once(source,'changedOriginals: "WITNESS_R4_RECORD_PIN",','changedOriginals: "WITNESS_WAIT_REGISTRY",')
    source=once(source,'oldReservation: "WITNESS_TICKET_IDENTITY",','oldReservation: "WITNESS_ACTIVATION_TICKET",')
    source=once(source,'const restore = new Map();','''const restore = new Map();
let virtualMs=0;
const markers=[];
let flushes=0;
const ticketBefore=read(ticket);''')
    source=once(source,'if (scenario==="absentTicket") edit(ticket,()=>fs.unlinkSync(ticket));',r"""if (["absentTicket","ticketDelayed","ticketAtDeadline","registryChangedWhileWaiting"].includes(scenario))
    edit(ticket,()=>fs.unlinkSync(ticket));
if (scenario==="registryChangedWhileWaiting") edit(live,()=>{});""")
    source=once(source,'    CoreApplication: {versionBuild:1719},',r"""    console:{writeln(line){markers.push(line);},flush(){flushes++;}},
    ElapsedTime:class {constructor(){this.start=virtualMs;}get value(){return (virtualMs-this.start)/1000;}},
    System:{msleep(ms){
        assert.equal(ms,100);
        virtualMs+=ms;
        if((scenario==="ticketDelayed"&&virtualMs===400)||(scenario==="ticketAtDeadline"&&virtualMs===15000))
            fs.writeFileSync(ticket,ticketBefore,{flag:"wx"});
        if(scenario==="registryChangedWhileWaiting"&&virtualMs===100)fs.appendFileSync(live," ");
    }},
    CoreApplication: {versionBuild:1719,processEvents(){}}, """)
    source=once(source,'const run = () => vm.runInNewContext(read(leaf("entry.js")).toString("ascii"),sandbox,{timeout:10000});',
                       'const run = () => { const raw=read(leaf("entry.js")).toString("ascii"); assert.ok(raw.startsWith("#engine v8\\n")); return vm.runInNewContext(raw.slice(11),sandbox,{timeout:10000}); };')
    source=once(source,'        assert.equal(calls,scenario==="gateChangedDuringIntegration"?8:0);',
                       '''        assert.equal(calls,scenario==="gateChangedDuringIntegration"?8:0);
        assert.equal(markers.filter(x=>x.startsWith("DSG_N11B_DONE ")).length,0);''')
    source=once(source,'        assert.equal(calls,8);',
                       '''        assert.equal(calls,8);
        const marker="DSG_N11B_DONE "+bind.binding.reservation+" "+digest(read(leaf("entry.js")))+" "+digest(read(receipt));
        assert.deepEqual(markers,["DSG_N11B_WAIT "+bind.binding.reservation+" "+digest(read(leaf("entry.js"))),marker]);
        assert.equal(flushes,2);''')
    return source


for name, transform in (("cattura.js", body),("prepara.py", prepare),("simula.cjs", simulator)):
    raw=transform(checked(name)).encode()
    if not (HERE/name).exists():
        with (HERE/name).open("xb") as file:
            file.write(raw)
    if (HERE/name).read_bytes()!=raw:
        raise ValueError("N11B_STARTUP_READBACK")