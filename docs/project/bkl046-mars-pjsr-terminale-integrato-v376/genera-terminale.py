"""Render a terminal-aware no-data program on the existing authenticated pipe envelope."""
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).parent
ROOT=HERE.parent
DEP=ROOT/"BKL046-MARS-PJSR-testimone-v351/prepara_avvio.py"
TEMPLATE=ROOT/"BKL046-MARS-PJSR-fine-script-v365/testimone-terminale.js"
PROOF=ROOT/"BKL046-MARS-PJSR-fine-script-v365/terminale.py"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("PJSR_TERMINAL_RENDER_PIN:"+path.name)
    return raw


def loader(path,pin):
    data={"__file__":str(path)}
    exec(compile(checked(path,pin),str(path),"exec"),data)
    return data


def render(scope,grant,*,verified_admission):
    base=loader(DEP,"07f3f6cfb6ba0060f1b048d86768de601f38823a7cccd14ec1108b688e36f7ec")
    proof=loader(PROOF,"22741d3e1dc93c42f2be77545d738a0f915cae5d84dfde14867a41be0d010d3d")
    frame=base["render"](scope,grant,verified_admission=verified_admission)
    marker=proof["expected_marker"](scope,frame["frameSha256"])
    template=checked(TEMPLATE,"a6528b56400b22c135286929447819b6e028661e783afa878c088e0787c96660")
    if not template.startswith((b"#engine v8\n",b"#engine v8\r\n")):
        raise ValueError("PJSR_TERMINAL_ENGINE")
    arguments=(frame["endpoint"],frame["frame"].decode("ascii"),marker)
    call="\ndsgPjsrWitness("+",".join(json.dumps(value) for value in arguments)+");\n"
    emitted=template+call.encode("ascii")
    return {**frame,"script":emitted,"scriptSha256":sha256(emitted).hexdigest(),"terminalMarker":marker}
