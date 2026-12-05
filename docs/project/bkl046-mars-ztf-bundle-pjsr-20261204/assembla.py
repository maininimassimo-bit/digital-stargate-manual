from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT, OUT = map(Path, sys.argv[1:])
FOLDER="BKL046-MARS-ZTF-fascicolo-componenti-20261204"
ARCHIVE="ed342c4d110aa1e8ec0af1a2f0642abe152c380405da45ffb947360cc7d69de5"
MANIFEST="db254a53e83793a0aac1f2840edf28439169be109cd59ad7403eeb3012fbdd03"
BRIDGE="c535c606c0ca86b9695e3b93a32a18d0abb4767ad0774aa94bffd182afe874ac"
PREFIX="BKL046-MARS-ZTF-"
SUFFIX="-20261204"
SLOTS=[
    ("gaia","Gaia-sonda-revisione","sonda-gaia.js",{}),
    ("orientation","orientamento-ingressi","orienta.js",{}),
    ("spfcSettings","callback-PJSR","spfc.js",{}),
    ("spfcReadback","callback-PJSR","rileggi-spfc.js",{}),
    ("spfc","orientamento-ingressi","calibra-ztf-orientato.js",
     {"orientation":["bindZtfViewOrientation"],"spfcSettings":["configureRedSpfc","monoSpfcProperties","applyPinnedCalibration"],
      "spfcReadback":["verifySavedSpfc"]}),
    ("modelSettings","callback-PJSR","configura-mgc.js",{}),
    ("modelReadback","callback-PJSR","rileggi-modello.js",{}),
    ("mgc","callback-PJSR","invoca-ztf.js",
     {"modelSettings":["configureReferenceModel"],"modelReadback":["readSignedModel"]}),
    ("treatment","applicazione-orion","applica.js",{}),
    ("orionReceipt","ricevuta-Orion","ricevuta.js",{}),
    ("m20Consent","consenso-M20","continua.js",{}),
    ("stages","stadi-candidati","stadi.js",{}),
]
PUBLIC={
    "captureGaia":"gaia.captureMARSLocalGaia",
    "bindOrientation":"orientation.bindZtfViewOrientation",
    "captureSpfc":"spfc.captureZtfSpfc",
    "invokeModel":"mgc.invokeZtfModel",
    "applyOrion":"treatment.applyCheckedOrion",
    "bindOrionPublication":"orionReceipt.bindZtfOrionPublication",
    "bindM20Continuation":"m20Consent.bindZtfM20Continuation",
    "buildStages":"stages.buildMarsZtfStages",
    "openLocalPipe":"openZtfLocalPipe",
}


def sha(raw):
    return sha256(raw).hexdigest()


def exact(raw,pin):
    if sha(raw)!=pin:
        raise ValueError("Bundle pin differs")
    return raw


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError("Fixture source changed")
    return source.replace(old,new)


def from_archive(z,manifest,folder,leaf):
    path=f"{PREFIX}{folder}{SUFFIX}/{leaf}"
    raw=exact(z.read(path),manifest[path]["sha256"])
    if len(raw)!=manifest[path]["byteLength"]:
        raise ValueError("Archive entry length differs")
    return raw


def bind_bridge():
    path=ROOT/"BKL046-MARS-DECam-PJSR-SPFC-20261203/pipe-attestazione.js"
    raw=exact(path.read_bytes(),BRIDGE).decode("utf-8")
    begin=raw.index("function openDecamPjsrPipe(")
    end=raw.index("\nfunction runDecamPjsrStages(",begin)
    transport=raw[begin:end].replace("openDecamPjsrPipe","openZtfLocalPipe")
    return once(transport,"   var file=new File();",
                '   var prefix = "\\\\\\\\.\\\\pipe\\\\BKL046-MARS-PIPE-";\n'
                '   if (typeof endpoint !== "string" || !endpoint.startsWith(prefix) || !/^[0-9a-f]{32}$/.test(endpoint.slice(prefix.length)))\n'
                '      throw Error("ZTF_PIPE_SCOPE");\n   var file=new File();')


def main():
    archive=ROOT/FOLDER/"fascicolo-componenti.zip"
    exact(archive.read_bytes(),ARCHIVE)
    members=[]
    bundle=['/* Generated PJSR library. Loading it performs no native operations. */',
            'var MarsZtfComponents = (function() { "use strict";']
    with ZipFile(archive) as z:
        manifest=json.loads(exact(z.read("fascicolo.json"),MANIFEST))
        pins={entry["path"]:entry for comp in manifest["components"] for entry in comp["files"]}
        for name,folder,file,dependencies in SLOTS:
            loaded=from_archive(z,pins,folder,file)
            members.append(dict(slot=name,file=file,sha256=sha(loaded)))
            bundle.append(f"const {name} = (function() {{")
            bundle.append("const module = {exports:{}};")
            for dependency,names in dependencies.items():
                bundle.append("const {"+",".join(names)+"} = "+dependency+";")
            bundle.append(loaded.decode("utf-8").rstrip())
            bundle.append("return Object.freeze(module.exports);\n})();")
        bundle.append(bind_bridge())
        bundle.append("return Object.freeze({")
        bundle.append(",\n".join(f"{key}: {value}" for key,value in PUBLIC.items()))
        bundle.append("});\n})();")
        bundle.append('if (typeof module !== "undefined" && module.exports) module.exports = MarsZtfComponents;')
        spfc=from_archive(z,pins,"orientamento-ingressi","prova-spfc-orientato.cjs").decode("utf-8")
        spfc=once(spfc,'Object.assign(globalThis,require("./spfc.js"),require("./rileggi-spfc.js"),require("./orienta.js"));\n'
                         'const {captureZtfSpfc} = require("./calibra-ztf-orientato.js");',
                         'const {captureSpfc:captureZtfSpfc} = require("./bundle-pjsr.js");')
        mgc=from_archive(z,pins,"callback-PJSR","prova-mgc.cjs").decode("utf-8")
        mgc=once(mgc,'const {invokeZtfModel}=require("./invoca-ztf.js");\n'
                     'Object.assign(globalThis,require("./configura-mgc.js"));',
                     'const {invokeModel:invokeZtfModel}=require("./bundle-pjsr.js");')
        a=mgc.index("   globalThis.readSignedModel=")
        b=mgc.index("   const hooks=",a)
        mgc=mgc[:a]+'''   globalThis.FileFormat=class{};
   globalThis.FileFormatInstance=class {
      open(path){assert.equal(path,plan.outputXisf);return [{ieeefpSampleFormat:true}];}
      readImage(){return true;}
      close(){}
   };
   globalThis.Rect=class {constructor(x0,y0,x1,y1){Object.assign(this,{x0,y0,x1,y1});}};
   globalThis.Image=class {
      constructor(){Object.assign(this,{width:3072,height:3080,numberOfChannels:1,numberOfNominalChannels:1,isReal:true});}
      getSamples(values){values.fill(changes.corruptModel ? NaN : .01);}
      free(){}
   };
'''+mgc[b:]
        mgc=once(mgc,"FIXTURE_CORRUPT_MODEL","MGC_MODEL_NONFINITE")
        for name,data in (("prova-spfc.cjs",spfc.encode("utf-8")),("prova-mgc.cjs",mgc.encode("utf-8")),
                          ("riferimento.json",from_archive(z,pins,"orientamento-ingressi","riferimento.json"))):
            (OUT/name).write_bytes(data)
    artifact=("\n".join(bundle)+"\n").encode("utf-8")
    (OUT/"bundle-pjsr.js").write_bytes(artifact)
    print(json.dumps(dict(bundleSha256=sha(artifact),componentArchiveSha256=ARCHIVE,componentManifestSha256=MANIFEST,
                          modules=members,bridgeSha256=BRIDGE,publicFunctions=sorted(PUBLIC),
                          nativeEntryConfigured=False),sort_keys=True,indent=2))


if __name__=="__main__":
    main()