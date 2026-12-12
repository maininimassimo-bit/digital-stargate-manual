from hashlib import sha256
from pathlib import Path


HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"BKL046-N11B-Drizzle-avvio-custodito-20261204"
PINS={
    "cattura.js":"55dd8b8d0aa5ed8aaca4d06ae18857232060209f4fb050ea9884e19d308aef53",
    "simula.cjs":"9ba61c6ccad4934913c48f0a3a769ef28c003e1bada2fd11a49ed502bd62eb7d",
    "prepara.py":"0b7084cd4d55c56a223aee022091836545f0f760f9ef71a1254d370e6311c5a0",
}


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"N11B_VISIBLE_CONSOLE_EDIT:{old[:60]}")
    return source.replace(old,new)


def read(name):
    raw=(OLD/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("N11B_VISIBLE_CONSOLE_SOURCE_PIN")
    return raw.decode("utf-8").replace("\r\n","\n")


def body(source):
    return once(source,"    const geometry = [];",'''    // Expose the transcript only after the ticket, original records and assets were verified.
    console.show();
    gate();
    const geometry = [];''')


def fixture(source):
    source=once(source,'    gateChangedDuringIntegration: "WITNESS_R4_RECORD_PIN"',
                '''    gateChangedDuringIntegration: "WITNESS_R4_RECORD_PIN",
    gateChangedWhileShowing: "WITNESS_R4_RECORD_PIN"''')
    source=once(source,'let flushes=0;', 'let flushes=0, shows=0;')
    source=once(source,'if (scenario==="gateChangedDuringIntegration") edit(live,()=>{});',
                'if (["gateChangedDuringIntegration","gateChangedWhileShowing"].includes(scenario)) edit(live,()=>{});')
    source=once(source,'console:{writeln(line){markers.push(line);},flush(){flushes++;}},',
                '''console:{
        writeln(line){markers.push(line);},
        flush(){flushes++;},
        show(){
            shows++;
            if(scenario==="gateChangedWhileShowing")fs.appendFileSync(live," ");
        }
    },''')
    source=once(source,'        assert.equal(markers.filter(x=>x.startsWith("DSG_N11B_DONE ")).length,0);',
                '''        assert.equal(markers.filter(x=>x.startsWith("DSG_N11B_DONE ")).length,0);
        assert.equal(shows,["gateChangedDuringIntegration","gateChangedWhileShowing"].includes(scenario)?1:0);''')
    source=once(source,'        assert.equal(flushes,2);','        assert.equal(flushes,2);\n        assert.equal(shows,1);')
    return source


def test_source(source):
    source=once(source,'"otherFiletimeWithPinnedBytes","alteredAsset","gateChangedDuringIntegration")',
                '"otherFiletimeWithPinnedBytes","alteredAsset","gateChangedDuringIntegration","gateChangedWhileShowing")')
    return once(source,'terminalMarkerReread=True,','terminalMarkerReread=True,consoleShownOnlyAfterBoundTicket=True,')


for name,convert in (("cattura.js",body),("simula.cjs",fixture),("prepara.py",test_source)):
    result=convert(read(name)).encode()
    file=HERE/name
    if not file.exists():
        with file.open("xb") as out:
            out.write(result)
    if file.read_bytes()!=result:
        raise ValueError("N11B_VISIBLE_CONSOLE_READBACK")