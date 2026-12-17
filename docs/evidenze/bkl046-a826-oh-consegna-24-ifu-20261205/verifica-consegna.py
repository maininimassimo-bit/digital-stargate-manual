from argparse import ArgumentParser
from base64 import b64decode
from hashlib import file_digest,sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


REPO = "maininimassimo-bit/digital-stargate-manual"
PINS = {
    "riscontro-a.json":"ad350b78327c53c510815acea0c1a861eb8e57c8ced00cf0e7b2260ca47e0633",
    "gruppi-24-omessi4-a.json":"276e87acda2e73f337ddd1755b8df9025cb32c2560fbd6e6bcd15a81079d087b",
    "omissioni-a.json":"1136363593dc2a803435c1df3769630d2c5ac02535e8cadffc15fb2d5dbc3bda",
    "isola-omissioni.py":"0b0272ab5a0ca86ddde79af7ab14c64ba1f6e6bc50bf5d3268ea332fae09ae1d",
    "sintetizza.py":"c5a6b8e0417bbab068449dd85d3453df8bd57bf0c7f6c7480bc44f9dd65c4d28",
    "sensibilita-ifu.py":"8e82043336016f1853297500d8b877204e3764ce016d9787384cffa28c2f2f57",
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read_pinned(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,f"{path.name}: digest differs")
    return raw


def member_pin(data):
    return {"bytes":len(data),"sha256":digest(data)}


def pack(source, destination):
    reading = json.loads(read_pinned(source/"riscontro-a.json",PINS["riscontro-a.json"]))
    members={**reading["readReports"],**PINS}
    expected_ifus={f"IFU-{number:02}.json" for number in range(1,25)}
    need(set(reading["readReports"])==expected_ifus,"Incomplete IFU inventory")
    records={}
    with ZipFile(destination,"x",compression=ZIP_DEFLATED,compresslevel=9) as bundle:
        for name,pin in sorted(members.items()):
            raw=read_pinned(source/name,pin)
            meta=ZipInfo(name,date_time=(2026,12,5,0,0,0))
            meta.compress_type=ZIP_DEFLATED
            meta.external_attr=0o100644<<16
            bundle.writestr(meta,raw,compresslevel=9)
            records[name]=member_pin(raw)
    return records


def subprocess_json(argv):
    result=subprocess.run(argv,capture_output=True,check=False,timeout=60)
    if result.returncode:
        raise RuntimeError(f"Child failed ({Path(argv[0]).name}): {result.stderr.decode(errors='replace')[-1000:]}")
    return result.stdout


def verify(archive, records):
    with tempfile.TemporaryDirectory(prefix="dsg-a826-public-readback-") as target:
        working=Path(target)
        with ZipFile(archive) as bundle:
            expected=set(records)
            infos=bundle.infolist()
            need(len(infos)==len(expected) and {info.filename for info in infos}==expected,"Invalid archive scope")
            for info in infos:
                name=info.filename
                need(not info.is_dir() and Path(name).name==name and info.file_size==records[name]["bytes"],
                     f"{name}: invalid ZIP member")
                raw=bundle.read(info)
                need(member_pin(raw)==records[name],f"{name}: member differs")
                with (working/name).open("xb") as file:
                    file.write(raw)
        command=[sys.executable,"-I","-S","-B"]
        subprocess_json(command+[str(working/"sintetizza.py"),str(working),str(working/"check-summary.json")])
        subprocess_json(command+[str(working/"sensibilita-ifu.py"),str(working/"riscontro-a.json"),
                                  str(working/"check-groups.json"),"--binding-sha256",PINS["riscontro-a.json"],"--omit","4"])
        subprocess_json(command+[str(working/"isola-omissioni.py"),str(working/"check-omissions.json")])
        for filename,pin in (("check-summary.json",PINS["riscontro-a.json"]),
                             ("check-groups.json",PINS["gruppi-24-omessi4-a.json"]),
                             ("check-omissions.json",PINS["omissioni-a.json"])):
            read_pinned(working/filename,pin)


def write_json(path,data):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(data,indent=2,sort_keys=True),file=out)


def file_meta(path):
    with path.open("rb") as stream:
        return {"bytes":path.stat().st_size,"sha256":file_digest(stream,"sha256").hexdigest()}


def build(source, archive, receipt):
    records=pack(source,archive)
    verify(archive,records)
    write_json(receipt,{"archive":file_meta(archive),"members":records,
                       "ifuCount":24,"publishedSummariesReproduced":3,
                       "rawFitsIncluded":False,"physicalSkyModelVerified":False})


def remote(archive, receipt, commit, prefix, output):
    expected=json.loads(receipt.read_bytes())
    response=json.loads(subprocess_json(["gh","api",
        f"repos/{REPO}/contents/{prefix}/{archive.name}?ref={commit}"]))
    need(response["encoding"]=="base64","Remote archive bytes unavailable")
    raw=b64decode(response["content"])
    need(member_pin(raw)==expected["archive"]==file_meta(archive),"Remote archive differs")
    with tempfile.TemporaryDirectory(prefix="dsg-a826-remote-bundle-") as target:
        remote_path=Path(target)/archive.name
        remote_path.write_bytes(raw)
        verify(remote_path,expected["members"])
    write_json(output,{"remoteCommit":commit,"gitBlob":response["sha"],"archive":member_pin(raw),
                       "verifiedExactMembers":len(expected["members"]),"ifuCount":24,
                       "publishedSummariesReproduced":3,"physicalSkyModelVerified":False})


def main():
    parser=ArgumentParser()
    commands=parser.add_subparsers(dest="command",required=True)
    for mode in ("build","remote"):
        branch=commands.add_parser(mode)
        branch.add_argument("archive",type=Path)
        branch.add_argument("receipt",type=Path)
        if mode=="build":
            branch.add_argument("source",type=Path)
        else:
            branch.add_argument("commit")
            branch.add_argument("prefix")
            branch.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.command=="build":
        build(args.source,args.archive,args.receipt)
    else:
        remote(args.archive,args.receipt,args.commit,args.prefix,args.output)


if __name__=="__main__":
    main()
