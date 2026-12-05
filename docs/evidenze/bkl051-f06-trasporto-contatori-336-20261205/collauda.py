from copy import deepcopy
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys


ROSTER = "BKL051-F06-estensione-controbilanciata-336-20261205/lista-a.csv"
ROSTER_PIN = "263ec43ff4c0ad7c6f3fc05097550a0823715240b1943913396b8b19305da807"
READER = "BKL051-F06-rilettura-trigger-288-20261205/verifica.py"
READER_PIN = "abab27e99499ca7e76da83b24685cfae5cde0bd6aec892b68153a209252935d2"
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
STOCK_CONFIG = sha256(b"synthetic monitor configuration for 336 review poses").hexdigest()
FORWARD = 'const fs=require("node:fs"); process.stdout.write(fs.readFileSync(0))'
ROUNDTRIP = 'const fs=require("node:fs"); process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8"))))'


def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name}: source digest differs")
    return raw


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def new_sources(roster, reader, offset):
    payload = {"monitorConfigurationSha256":STOCK_CONFIG,"sessions":[]}
    exports = []
    for number in (1,2):
        section = [r for r in roster if r["session"]==str(number)]
        assert len(section)==168
        anchor_positions = (11,30000,65000,95000,127000,158000,190000)
        anchors = [{"monitorTick":offset+n,"hostQpcBracket":[offset+n+2,offset+n+5]}
                   for n in anchor_positions]
        record={"session":number,"edgeSource":"qhy695a_trigger_out","monitorCounterId":"lab-1",
                "monitorFrequencyHz":1000000,"observedPolarity":"active-high","anchors":anchors,"frames":[]}
        for index,row in enumerate(section):
            assert int(row["reviewOrder"])==index+1
            base = offset + 43 + index*1024
            leaf = row["expectedLeaf"]
            record["frames"].append({
                "reviewOrder":index+1,"slotOrigin":row["slotOrigin"],
                "canonicalBlockSequence":int(row["blockSequence"]) if row["blockSequence"] else None,
                "blockId":row["blockId"],"frame":int(row["frame"]),
                "connectionId":f"test-{number}","originalName":leaf,
                "originalSha256":sha256(leaf.encode()).hexdigest(),
                "startTriggerBracket":[base,base+5],"endTriggerBracket":[base+23,base+28],
            })
        assert all(anchor["hostQpcBracket"][1]<2**64 for anchor in anchors)
        dump={"schema":reader["SCHEMA"],"configurationSha256":STOCK_CONFIG,
              "metadata":{key:record[key] for key in reader["METADATA"]},
              "events":[{key:row[key] for key in reader["EVENT"]} for row in record["frames"]]}
        raw = encode(dump)
        exports.append(raw)
        record["monitorOriginalSha256"]=sha256(raw).hexdigest()
        payload["sessions"].append(record)
    return payload,exports


def node_round(node, script, raw):
    call = subprocess.run([str(node),"-e",script],input=raw,capture_output=True,check=True,timeout=15)
    return call.stdout


def refused(reader, payload, exports, label):
    try:
        reader["reconcile"](payload,exports,configuration_pin=STOCK_CONFIG)
    except ValueError as exc:
        assert str(exc)==label
        return label
    raise AssertionError(f"Unexpected acceptance for {label}")


def exercise(node, reader, roster, offset):
    payload,exports = new_sources(roster,reader,offset)
    forwards = [node_round(node,FORWARD,raw) for raw in exports]
    rewritten = [node_round(node,ROUNDTRIP,raw) for raw in exports]
    assert forwards==exports and all(a!=b for a,b in zip(exports,rewritten,strict=True))
    results = reader["reconcile"](payload,forwards,configuration_pin=STOCK_CONFIG)
    assert [row["matchedRawTriggerEvents"] for row in results]==[168,168]
    counts = dict(monitorAnchors=0,hostQpcEndpoints=0,frameEdgeEndpoints=0)
    for exact,converted in zip(exports,rewritten,strict=True):
        a,b = json.loads(exact),json.loads(converted)
        for left,right in zip(a["metadata"]["anchors"],b["metadata"]["anchors"],strict=True):
            counts["monitorAnchors"]+=left["monitorTick"]!=right["monitorTick"]
            counts["hostQpcEndpoints"]+=sum(x!=y for x,y in zip(left["hostQpcBracket"],right["hostQpcBracket"],strict=True))
        for left,right in zip(a["events"],b["events"],strict=True):
            for key in ("startTriggerBracket","endTriggerBracket"):
                counts["frameEdgeEndpoints"]+=sum(x!=y for x,y in zip(left[key],right[key],strict=True))
    assert all(counts.values())
    first_error = refused(reader,payload,rewritten,"F06_TRIGGER_EXPORT_HASH")
    rehashed = deepcopy(payload)
    for record,raw in zip(rehashed["sessions"],rewritten,strict=True):
        record["monitorOriginalSha256"]=sha256(raw).hexdigest()
    second_error = refused(reader,rehashed,rewritten,"F06_TRIGGER_EXPORT_METADATA")
    partially_changed = deepcopy(exports)
    altered = json.loads(partially_changed[0])
    altered["events"][120]["startTriggerBracket"][0]+=1
    partially_changed[0]=encode(altered)
    untouched_anchors = deepcopy(payload)
    untouched_anchors["sessions"][0]["monitorOriginalSha256"]=sha256(partially_changed[0]).hexdigest()
    third_error = refused(reader,untouched_anchors,partially_changed,"F06_TRIGGER_EXPORT_EVENT")
    return {"offsetDecimal":str(offset),"byteExactForwardedEvents":336,"roundedFields":counts,
            "refusals":[first_error,second_error,third_error]}


def main():
    root,node,output = map(Path,sys.argv[1:])
    with node.open("rb") as file:
        assert file_digest(file,"sha256").hexdigest()==NODE_PIN
    runtime=subprocess.check_output([str(node),"--version"],text=True,timeout=10).strip()
    assert runtime=="v24.22.3"
    csv_source=load(root/ROSTER,ROSTER_PIN)
    roster=list(csv.DictReader(StringIO(csv_source.decode())))
    assert len(roster)==336
    path=root/READER
    text=load(path,READER_PIN).decode()
    for original,replacement in (('== 144,','== 168,'),('"matchedRawTriggerEvents": 144','"matchedRawTriggerEvents": 168')):
        assert text.count(original)==1
        text=text.replace(original,replacement)
    reader={"__file__":str(path),"__name__":"f06_336_transport_fixture"}
    exec(compile(text,str(path),"exec"),reader)
    report={"node":runtime,"nodeSha256":NODE_PIN,"rosterSha256":ROSTER_PIN,"readbackSourceSha256":READER_PIN,
            "synthetic":True,"admissionRequested":False,"physicalCaptureQualified":False,
            "cases":[exercise(node,reader,roster,offset) for offset in (2**53+17,2**64-2**40)]}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True),file=out)


if __name__=="__main__":
    main()
