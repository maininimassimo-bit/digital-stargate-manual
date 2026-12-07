"""Verify the exact plan envelope using the attested operator public key."""
from base64 import b64decode,b64encode
from hashlib import file_digest,sha256
import json
from pathlib import Path
import subprocess

from conferma import PIN,require,wire
from fonte_r4 import from_pairs,identity,open_record
from pipe_firmatario import verified_scope
from vault_dpapi import NODE,NODE_PIN

READER=Path(__file__).with_name("verifica-piano-firmato.cjs")
READER_PIN="c1765dcf78cc2498f7b93a390816cd1fd984894c769bb55d38cecb4007327dd8"


def bind_signed_plan(*,authority,claim,configuration,envelope):
    admitted=verified_scope(authority.read())
    binding_pin=configuration["validatedLaunchBindingSha256"]
    require(isinstance(binding_pin,str) and PIN.fullmatch(binding_pin) and
            type(envelope) is bytes and 0<len(envelope)<=24576,"ZTF_BOUND_PLAN_CONFIGURATION")
    document=wire(dict(trust=configuration["trustRaw"],trustSha256=configuration["trustSha256"],
        envelope=b64encode(envelope).decode("ascii"),bindingSha256=binding_pin,claim=claim,admission=admitted))
    files={NODE:(identity(NODE),NODE_PIN),READER:(identity(READER),READER_PIN)}
    with open_record(NODE) as runtime,open_record(READER) as verifier:
        require(file_digest(runtime,"sha256").hexdigest()==NODE_PIN and
                file_digest(verifier,"sha256").hexdigest()==READER_PIN and
                all(identity(p)==values[0] for p,values in files.items()),"ZTF_BOUND_PLAN_RUNTIME")
        result=subprocess.run([str(NODE),str(READER)],input=document,capture_output=True,timeout=4,
            creationflags=subprocess.CREATE_NO_WINDOW)
        require(not result.stderr and 0<len(result.stdout)<=65536 and
                all(identity(p)==values[0] for p,values in files.items()),"ZTF_BOUND_PLAN_RUNTIME")
    answer=json.loads(result.stdout,object_pairs_hook=from_pairs)
    require(result.returncode==0 and set(answer)=={"binding"},answer.get("reason","ZTF_BOUND_PLAN_REFUSED"))
    raw=b64decode(answer["binding"],validate=True)
    require(0<len(raw)<=16384 and sha256(raw).hexdigest()==binding_pin,"ZTF_BOUND_PLAN_READBACK")
    binding=json.loads(raw,object_pairs_hook=from_pairs)
    require(wire(binding)==raw and authority.read()==admitted,"ZTF_BOUND_PLAN_READBACK")

    def verify(candidate):
        return authority.read()==admitted and wire(candidate)==raw
    return binding,verify
