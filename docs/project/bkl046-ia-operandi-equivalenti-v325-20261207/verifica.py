"""Compare semantically equivalent operand encodings with a fixed local model."""
import hashlib
import json
from pathlib import Path
import sys

PIN="8429425b54a4a4403e18b623e639d3145d0cd278c31abda636e03c55eedcfe26"
SOURCE="BKL046-IA-Conoscenza-v324-v325-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(runtime,sources,protocol,output):
    plan=json.loads(checked(protocol,PIN))
    archive=sources/SOURCE
    old_protocol=archive/"protocollo.json"
    checked(old_protocol,plan["priorProtocolSha256"])
    code=checked(archive/"verifica.py",plan["runnerSha256"]).decode("ascii")
    clean='    spec=json.loads(checked(protocol,PIN))'
    arms='    chains={"v324":["324","323","322"],"v325":["325","324","323","322"]}'
    evidence='            evidence={key:r["value"] for key,r in (("a",left),("b",right)) if r is not None}'
    output_schema='schema="BKL046_LOCAL_KNOWLEDGE_VERSION_V324_V325_RESULT_V1",protocolSha256=PIN'
    if any(code.count(line)!=1 for line in (clean,arms,evidence,output_schema)):
        raise ValueError("Pinned local inference interface changed")

    def transform(name, left, relation, right, expected):
        if name=="exchanged":
            left,right=right,left
            relation={"==":"==",">":"<"}[relation]
        if left is None or right is None:
            compare="UNKNOWN"
        elif relation=="==":
            compare="YES" if type(left["value"]) is type(right["value"]) and left["value"]==right["value"] else "NO"
        elif relation==">":
            compare="YES" if left["value"]>right["value"] else "NO"
        else:
            compare="YES" if left["value"]<right["value"] else "NO"
        if compare!=expected:
            raise ValueError("Adapter changed the comparison semantics")
        return left,relation,right

    code=code.replace(clean,clean+'\n    spec["prompt"]=equivalent_prompt')
    code=code.replace(arms,'    chains={arm:["325","324","323","322"] for arm in ("canonical","exchanged")}')
    code=code.replace(evidence,
        '            left,rendered_operator,right=transform(arm,left,operator,right,expected)\n'+evidence)
    code=code.replace('operator=operator,operandB="path:b"', 'operator=rendered_operator,operandB="path:b"')
    code=code.replace(output_schema,
        'schema="BKL046_LOCAL_EQUIVALENT_OPERANDS_V325_RESULT_V1",protocolSha256=equivalent_pin')
    scope=dict(__name__="frozen_inference",equivalent_prompt=plan["systemInstruction"],
               equivalent_pin=PIN,transform=transform)
    exec(compile(code,"frozen-local-inference","exec"),scope)
    scope["main"](runtime,sources,old_protocol,output)

if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
