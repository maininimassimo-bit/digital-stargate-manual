"""Freeze the unified MARS orientation candidate and no runtime credentials."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

here = Path(__file__).parent
repo = here.parent
bridge = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
previous = repo/"BKL046-MARS-ZTF-V9-Ingresso-Interattivo-20261208"
integrated = repo/"BKL046-MARS-ZTF-V9-Pacchetto-Orientamento-Integrato-20261208"
bridge_pin = "ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
candidate = {
    "Caricatore-SCM":("canale_osservatore_sonda.py","preflight_autorita.py"),
    "Custodia-Launcher":("custodia_launcher.py",),
    "Controllo-Custodito":("controllo_custodito.py",),
    "Handoff-Padre":("dispatch_padre.py",),
    "Ingresso-SCM":("ingresso_servizio.py",),
    "Consegna-SCM":("consegna_scm.py","dispatcher_sonda.py"),
    "Identita-Emittente-SCM":("padre_operativo.py",),
    "Custodia-Processi":("controller_dispatch.py","custodia_processi.py"),
    "Launcher-Integrato":("launcher_orientamento.py",),
    "Osservatore-Operativo":("emittente_sonda.py","identita_emittente.py"),
    "Firma-Osservatore":("firma_osservatore.py","osservatore_con_vault.py"),
    "Handoff-Osservatore":("handoff_osservatore.py",)
}
assets={"ponte-sonda.cjs","autorita-sonda.cjs","consumo-sonda.cjs","verifica-osservazione-sonda.cjs",
        "ammissione.js","host_nativo.js","profilo_nativo.js","sonda-orientamento.js","ponte_ricevuta.js",
        "piano-statico.json"}
role_roots={"dispatcher_sonda.py","launcher_orientamento.py","padre_operativo.py",
            "handoff_osservatore.py","dpapi-precedente.py","ingresso_interattivo.py"}


def freeze(target):
    raw=(bridge/"manifest.json").read_bytes()
    if sha256(raw).hexdigest()!=bridge_pin:
        raise ValueError("BRIDGE_MANIFEST_PIN")
    bundle={}
    for item in json.loads(raw)["files"]:
        if not item["file"].startswith("probe/"):
            continue
        leaf=Path(item["file"]).name
        payload=(bridge/"probe"/leaf).read_bytes()
        if sha256(payload).hexdigest()!=item["sha256"] or len(payload)!=item["bytes"]:
            raise ValueError(leaf)
        bundle[leaf]=payload
    for part, leaves in candidate.items():
        root=repo/("BKL046-MARS-ZTF-V9-"+part+"-20261208")
        for leaf in leaves:
            bundle[leaf]=(root/leaf).read_bytes()
    bundle["osservatore_operativo.py"]=(integrated/"osservatore_operativo.py").read_bytes()
    bundle["capacita_interattiva.py"]=(previous/"capacita_interattiva.py").read_bytes()
    for leaf in ("ingresso_interattivo.py","dispatcher_sonda.py","controllo_custodito.py"):
        bundle[leaf]=(here/leaf).read_bytes()

    required=set(assets)
    pending=set(role_roots)
    while pending:
        leaf=pending.pop()
        if leaf in required:
            continue
        required.add(leaf)
        tree=ast.parse(bundle[leaf],filename=leaf)
        for node in ast.walk(tree):
            modules=([node.module] if isinstance(node,ast.ImportFrom) else
                     [name.name for name in node.names] if isinstance(node,ast.Import) else [])
            for module in modules:
                if module:
                    dependency=module.partition(".")[0]+".py"
                    if dependency in bundle and dependency not in required:
                        pending.add(dependency)

    (target/"probe").mkdir(parents=True)
    records=[]
    for leaf in sorted(required):
        payload=bundle[leaf]
        (target/"probe"/leaf).write_bytes(payload)
        records.append(dict(file="probe/"+leaf,bytes=len(payload),sha256=sha256(payload).hexdigest()))
    packet=json.dumps(dict(schema="ZTF_ORIENTATION_SCM_PACKAGE_V1",files=records),
                      sort_keys=True,separators=(",",":")).encode("ascii")
    (target/"manifest-scm.json").write_bytes(packet)
    (target/"carica_scm.py").write_bytes((previous/"carica_scm.py").read_bytes())
    (target/"avvia_interattivo.py").write_bytes((here/"avvia_interattivo.py").read_bytes())
    return dict(manifestSha256=sha256(packet).hexdigest(), files=len(records),
                loaderSha256=sha256((target/"carica_scm.py").read_bytes()).hexdigest())


if __name__=="__main__":
    print(json.dumps(freeze(Path(sys.argv[1])),sort_keys=True))
