"""Generate a role-bound candidate from the reviewed inputs without launching PixInsight."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
PRIOR=HERE.parent/"BKL046-N11B-Drizzle-codice-visivo-20261204"
PINS={"cattura.js":"00599aebafedc1d07cd4a3e1b54c112b5463e128d44f973de84f58e7dbdbf81a",
      "prepara.py":"3941bfc38479d6b956e18d350af6e3d4c4d3cc924c4b23c148b4991d02abc1cc",
      "simula.cjs":"f479d581e0dd3a2dcb9ad5878396e0018313b5345b7959df1bbc1ba651022513"}

def read(name):
    raw=(PRIOR/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Different pinned candidate: {name}")
    return raw.decode("utf-8-sig")

def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"Candidate boundary changed: {old[:80]}")
    return source.replace(old,new)

def generate(root):
    source=read("cattura.js")
    start='        console.writeln("DSG_N11B_WAIT " + activation.reservation + " " + digest(files.entry));'
    source=once(source,start,start+'''
        console.writeln(visualCode("WAIT", activation.reservation, digest(files.entry)));
'''.rstrip("\n"))
    function='    function object(path) {'
    common='''    function visualCode(role, reservation, entry, receipt) {
        const fields = ["BKL046-N11B-VISUAL-V2", role, reservation, entry];
        if (role === "DONE") fields.push(receipt);
        const visualHash = new CryptographicHash(CryptographicHash.SHA256)
            .hash(ByteArray.stringToUTF8(fields.join("\\n"))).toHex();
        const digits = (BigInt("0x" + visualHash.slice(0, 16)) % 1000000000000000000n).toString().padStart(18, "0");
        return "DSG " + digits.slice(0, 6) + " " + digits.slice(6, 12) + " " + digits.slice(12);
    }

'''
    source=once(source,function,common+function)
    first=source.index('        const visualInput = ["BKL046-N11B-VISUAL-V1"')
    last=source.index("        console.flush();",first)
    source=source[:first]+'''        console.writeln(visualCode("DONE", bind.reservation, bind.entrySha256, receiptSha256));
'''+source[last:]
    for name,value in (("cattura.js",source),):
        with (root/name).open("x", encoding="utf-8", newline="\n") as file:
            file.write(value)
    return sha256((root/"cattura.js").read_bytes()).hexdigest()

if __name__=="__main__":
    print(json.dumps({"candidateSha256":generate(Path(sys.argv[1])),"nativeExecutions":0}))
