import argparse
import hashlib
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile


ARCHIVE = "47f566e4b227e8b1ef1fca6d98840567a5688aefa31de215a431bbc13b9c34d6"
BODY = "a9efb55d824d9b729b5ea7016b2450e205be68c80b28a19471bf7e3ee1e9ff4a"
ASSESSOR = "cf0aa747add6a7550cdaaabed048ebdac1cc91b426d8e48a173ce8da45b93f17"
NS = "http://www.pixinsight.com/xdrz"
ET.register_namespace("",NS)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"Different source: {path.name}")
    return raw


def exact_replace(text, old, new):
    if text.count(old)!=1:
        raise ValueError("Frozen body substitution boundary differs")
    return text.replace(old,new)


def prepare(package, body, assessor, stage):
    root=stage.absolute()
    if root.parent.resolve(strict=True)!=root.parent or root.exists():
        raise ValueError("New canonical stage required")
    read(assessor,ASSESSOR)
    source=read(body,BODY).decode()
    source=exact_replace(source,'var patterns = ["RGGB", "GRBG", "GBRG", "BGGR"];',
                         'var patterns = ["RGGB"];')
    source=exact_replace(source,'var arms = ["distinct", "repeated", "weighted", "matching", "nonmatching"];',
                         'var arms = ["distinct"];')
    source=exact_replace(source,'BKL046_CFA_SQUARE_DROP_STAGING_V1','BKL046_CFA_GEOMETRY_STAGING_V1')
    start=source.index("   require(stage.referenceArchiveSha256")
    end=source.index("   require(typeof products",start)
    source=source[:start]+(
        f'   require(stage.geometryArchiveSha256 === "{ARCHIVE}", "Wrong geometry archive");\n'
        '   require(Array.isArray(stage.cases) && stage.cases.length === 1, "Unexpected case count");\n'
    )+source[end:]
    contents={}
    sidecars=[]
    pinned=read(package,ARCHIVE)
    with zipfile.ZipFile(io.BytesIO(pinned)) as z:
        manifest=json.loads(z.read("manifest.json"))
        wanted={f"frame-{frame:02d}{suffix}" for frame in range(16)
                for suffix in ("-cfa.fits","-rgb.fits",".xdrz")}
        wanted.add("geometry.json")
        if sorted(z.namelist())!=sorted(wanted|{"manifest.json"}) or set(manifest["files"])!=wanted:
            raise ValueError("Archive geometry inventory differs")
        for name in sorted(wanted):
            raw=z.read(name)
            if sha(raw)!=manifest["files"][name]:
                raise ValueError("Archive member differs")
            if name.endswith(".fits"):
                contents["RGGB/"+name]=raw
        for frame in range(16):
            stem=f"frame-{frame:02d}"
            xdrz=ET.fromstring(z.read(stem+".xdrz"))
            for tag,kind in (("CFASourceImage","cfa"),("SourceImage","rgb")):
                node=xdrz.find(f"{{{NS}}}{tag}")
                leaf=f"{stem}-{kind}.fits"
                if node is None or node.text!=leaf or (kind=="cfa" and node.attrib.get("pattern")!="RGGB"):
                    raise ValueError("Wrong bound source")
                node.text=(root/"RGGB"/leaf).as_posix()
            relative=f"RGGB/{stem}-distinct.xdrz"
            contents[relative]=ET.tostring(xdrz,encoding="utf-8",xml_declaration=True)
            sidecars.append(relative)
    stage_manifest=dict(schema="BKL046_CFA_GEOMETRY_STAGING_V1",stageRoot=root.as_posix(),
                        geometryArchiveSha256=ARCHIVE,assessorSha256=ASSESSOR,sourceCoverageBodySha256=BODY,
                        cases=[dict(pattern="RGGB",arm="distinct",sidecars=sidecars)],
                        sha256={name:sha(raw) for name,raw in sorted(contents.items())})
    manifest_raw=(json.dumps(stage_manifest,sort_keys=True,indent=2)+"\n").encode()
    products=(root/"products").as_posix()
    args=json.dumps(stage_manifest,separators=(",",":"),ensure_ascii=True)
    receipt=json.dumps(products+"/receipt.json")
    wrapper=f"""
(function () {{
   if (CoreApplication.versionBuild !== 1719 || ImageWindow.windows.length !== 0)
      throw new Error("Unexpected build or work area");
   var receipt = {receipt};
   if (File.exists(receipt))
      throw new Error("Receipt already exists");
   var result = {{stageSha256: "{sha(manifest_raw)}", cases: [], complete: false}};
   try {{
      result.cases = runCoverageBatch({args}, {json.dumps(products)});
      result.complete = result.cases.length === 1;
   }} catch (error) {{
      result.error = String(error);
   }}
   File.writeTextFile(receipt, JSON.stringify(result));
   if (!result.complete)
      throw new Error("Geometry witness incomplete");
}})();
"""
    script=("#engine v8\n"+source+wrapper).encode()
    contents["stage-manifest.json"]=manifest_raw
    contents["entry.js"]=script
    root.mkdir(exist_ok=False)
    (root/"products"/"RGGB"/"distinct").mkdir(parents=True)
    for name,payload in contents.items():
        path=root/name
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as file:
            file.write(payload)
        if path.read_bytes()!=payload:
            raise ValueError("Stage bytes differ")
    for relative in sidecars:
        node=ET.parse(root/relative).getroot()
        for tag in ("CFASourceImage","SourceImage"):
            path=Path(node.findtext(f"{{{NS}}}{tag}"))
            staged=path.relative_to(root).as_posix()
            if staged not in contents or path.read_bytes()!=contents[staged]:
                raise ValueError("Absolute source binding failed")
    return dict(stageManifestSha256=sha(manifest_raw),entrySha256=sha(script),images=32,sidecars=16,
                coverageRunsIncluded=0,pixInsightStarted=False,admissionRequested=False)


def main():
    parser=argparse.ArgumentParser()
    for arg in ("archive","body","assessor","stage","report"):
        parser.add_argument(arg,type=Path)
    p=parser.parse_args()
    report=prepare(p.archive,p.body,p.assessor,p.stage)
    with p.report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
