"""Run the pinned prior scientific rehearsal with only the visual marker changes."""
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
builder=runpy.run_path(str(HERE/"prepara-v2.py"))
once=builder["once"]
read=builder["read"]

def main():
    shim=read("simula.cjs")
    old='''        assert.equal(markers.length,3);
        assert.equal(markers[0],"DSG_N11B_WAIT "+bind.binding.reservation+" "+digest(read(leaf("entry.js"))));
        assert.equal(markers[1],marker);
        assert.match(markers[2],/^DSG [0-9]{6} [0-9]{6} [0-9]{6}$/);'''
    new='''        function evidenceCode(role, receiptPin) {
            const fields=["BKL046-N11B-VISUAL-V2",role,bind.binding.reservation,digest(read(leaf("entry.js")))];
            if(role==="DONE") fields.push(receiptPin);
            const first=crypto.createHash("sha256").update(fields.join("\\n")).digest().readBigUInt64BE(0);
            const digits=(first % 1000000000000000000n).toString().padStart(18,"0");
            return "DSG " + digits.slice(0,6) + " " + digits.slice(6,12) + " " + digits.slice(12);
        }
        assert.equal(markers.length,4);
        assert.equal(markers[0],"DSG_N11B_WAIT "+bind.binding.reservation+" "+digest(read(leaf("entry.js"))));
        assert.equal(markers[1],evidenceCode("WAIT"));
        assert.equal(markers[2],marker);
        assert.equal(markers[3],evidenceCode("DONE",digest(read(receipt))));'''
    shim=once(shim.replace("\r\n","\n"),old,new)
    file=HERE/"simula.cjs"
    if file.exists():
        if file.read_text(encoding="utf-8")!=shim:
            raise ValueError("Pinned emulation source changed")
    else:
        with file.open("x", encoding="utf-8", newline="\n") as out:
            out.write(shim)
    source=read("prepara.py")
    begin=source.index('        expected = visual["derive"]')
    end=source.index('        seal=',begin)
    replacement='''        reservation=issue["binding"]["reservation"]
        entry=issue["binding"]["entrySha256"]
        receipt_pin=q["digest"]((stage/"receipt.json").read_bytes())
        expected=(visual["derive"]("WAIT",reservation,entry),visual["derive"]("DONE",reservation,entry,receipt_pin))
        observed=[line.removeprefix("[mock UTC] ") for line in log.decode("utf-8-sig").splitlines() if line.startswith("[mock UTC] DSG ")]
        need(observed==list(expected),"PACKAGE_VISUAL_ROLE_LOG")
'''
    source=source[:begin]+replacement+source[end:]
    exec(compile(source,"pinned-rehearsal","exec"),
         {"__name__":"__main__","__file__":str(__file__)})

if __name__=="__main__":
    main()
