from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
import sys

base=Path(__file__).resolve().parent
repo="maininimassimo-bit/digital-stargate-manual"
absent=object()

def sha(raw):
    return sha256(raw).hexdigest()

def document(spec):
    endpoint=f"repos/{repo}/contents/docs/project/{spec['file']}?ref={spec['commit']}"
    value=json.loads(check_output(["gh","api",endpoint]))
    assert value["encoding"]=="base64"
    raw=b64decode(value["content"])
    assert sha(raw)==spec["sha"]
    return json.loads(raw)

def select(doc,path):
    for key in path.split("."):
        if not isinstance(doc,dict) or key not in doc:
            return absent
        doc=doc[key]
    return doc

def lookup(chain,path):
    for version,doc in chain:
        value=select(doc,path)
        if value is not absent:
            return value,version
    return absent,None

def evaluate(chain,rule,first,second):
    a,source=lookup(chain,first)
    b,relative=lookup(chain,second) if isinstance(second,str) else (second,None)
    if a is absent or b is absent:
        return dict(value=None,source=source,referenceSource=relative)
    assert type(a) is type(b)
    if rule=="eq":
        result=a==b
    elif rule=="gt":
        assert type(a) is int
        result=a>b
    else:
        raise ValueError("OPERATOR")
    return dict(value=result,source=source,referenceSource=relative)

def bound(child,parent,expected_digest):
    if child["parentSha256"]!=expected_digest:
        raise ValueError("PARENT_HASH")
    if child["baseVersion"]!=parent["baseline"]:
        raise ValueError("BASE_VERSION")
    return (("94",child),("93",parent))

def main():
    assert sys.argv[1:] in ([],["--verify"])
    raw=(base/"protocollo.json").read_bytes()
    pin=sha(raw)
    assert pin==(base/"protocollo.sha256").read_text().strip()
    plan=json.loads(raw.decode("utf-8-sig"))
    old,new=(document(plan["versions"][key]) for key in ("93","94"))
    assert old["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V93"
    assert new["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V94"
    parent=plan["versions"]["93"]["sha"]
    browsers=((("93",old),),(("94",new),),bound(new,old,parent))
    rejected=[]
    for key,value,expected in (("parentSha256","0"*64,"PARENT_HASH"),("baseVersion","0","BASE_VERSION")):
        try:
            bound(dict(new,**{key:value}),old,parent)
        except ValueError as error:
            assert str(error)==expected
            rejected.append(expected)
        else:
            raise AssertionError(expected)
    rows=[]
    for ident,op,a,b,*expected in plan["frozenCommands"]:
        results=[evaluate(chain,op,a,b) for chain in browsers]
        assert [row["value"] for row in results]==expected,ident
        rows.append(dict(id=ident,old=results[0],isolatedNew=results[1],boundNew=results[2]))
    assert len(rows)==len({row["id"] for row in rows})==16
    summary=dict(claims=len(rows),
        resolvedNewClaims=sum(row["old"]["value"] is None and row["boundNew"]["value"] is not None for row in rows),
        supportedOldClaimsLostWithoutParent=sum(row["old"]["value"] is not None and row["isolatedNew"]["value"] is None for row in rows),
        supportedOldClaimsLostWithParent=sum(row["old"]["value"] is not None and row["boundNew"]["value"] is None for row in rows),
        conflictingOldScopedConclusions=sum(row["old"]["value"] is not None and row["boundNew"]["value"] is not None and
                                           row["old"]["value"]!=row["boundNew"]["value"] for row in rows),
        unknownAfterBinding=sum(row["boundNew"]["value"] is None for row in rows))
    result=dict(protocolSha256=pin,lineageRejections=rejected,summary=summary,results=rows,
                providerCalls=0,independentConfirmationUnits=0,scientificClosures=0)
    data=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro.json"
    if sys.argv[1:]:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as handle:
            handle.write(data)
    print(json.dumps(summary))

if __name__=="__main__":
    main()
