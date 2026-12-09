"""Locate the restricted direct-load failure among Windows DLL dependencies."""
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
from struct import unpack_from
import sys
import tempfile


O = Path("O:/")
ROOT = Path(__file__).parent
LOADER = O / "BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py"
DIRECT = O / "BKL046-R18-R2-Diagnosi-LoadLibrary-20261209/diagnostica.py"
MINIMAL = O / "BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209/diagnostica.py"
TRACE = O / "BKL046-R18-R2-Diagnosi-Import-Nativi-20261209/diagnostica.py"
EVENTS = O / "BKL046-R18-R2-Traccia-Eventi-Loader-20261209/diagnostica.py"
PROTOCOL = "046658490686491f71550ae74834f375b0886ea34520aae513e4efcd16eb65da"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def execute(path, raw, additions=None):
    scope = dict(__file__=str(path), __name__="isolated_dll_graph")
    scope.update(additions or {})
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


def imports(raw):
    nt, = unpack_from("<I", raw, 60)
    if raw[:2] != b"MZ" or raw[nt:nt+4] != b"PE\0\0":
        raise ValueError("PE header differs")
    machine, count, *_unused, size, _last = unpack_from("<HHIIIHH", raw, nt+4)
    header = nt+24
    if machine != 0x8664 or size < 128 or unpack_from("<H", raw, header)[0] != 0x20B:
        raise ValueError("PE32+ architecture differs")
    rows = [unpack_from("<III", raw, header+size+index*40+12) for index in range(count)]

    def offset(rva, length):
        for start, section_size, base in rows:
            current = base+rva-start
            if start <= rva and rva+length <= start+section_size and current+length <= len(raw):
                return current, min(base+section_size, len(raw))
        raise ValueError("RVA outside file-backed section")

    rva, size = unpack_from("<II", raw, header+120)
    if not rva or not size:
        return []
    table, _ = offset(rva, size)
    result = []
    for pos in range(table, table+size-19, 20):
        data = unpack_from("<5I", raw, pos)
        if not any(data):
            return sorted(result)
        name, limit = offset(data[3], 1)
        result.append(raw[name:raw.index(b"\0", name, limit)].decode("ascii").lower())
    raise ValueError("No complete import descriptor terminator")


def compare_source(pins):
    source, ending = pinned(LOADER, pins["launcher"]).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    if ending.strip():
        raise ValueError("Frozen launch boundary differs")
    source = once(source, "def process_case(token,names,exe,args,work,desktop):",
                  "def process_case(token,names,exe,args,work,desktop,debug=False):")
    source = once(source, "False,0x08000004,None,str(work)",
                  "False,(0x0000000C | (2 if debug else 0)),None,str(work)")
    source = once(source, '        if resume(proc.thread)!=1:',
                  '        if debug:\n'
                  '            observed = trace_child(globals(), proc, work, event_type)\n'
                  '            return dict(created=True, restrictedListVerified=True, **observed)\n'
                  '        if resume(proc.thread)!=1:')
    return source


def main(output):
    plan = json.loads(pinned(ROOT / "protocollo.json", PROTOCOL))
    pins, targets = plan["pins"], plan["targets"]
    prior = json.loads(pinned(DIRECT.with_name("riscontro.json"), pins["directReport"]))
    expected = {(r["profile"], r["name"]): r["exit"] for r in prior["records"]}
    direct = execute(DIRECT, pinned(DIRECT, pins["direct"]))
    pe = execute(MINIMAL, pinned(MINIMAL, pins["minimal"]))
    trace = execute(TRACE, pinned(TRACE, pins["trace"]))
    events = execute(EVENTS, pinned(EVENTS, pins["events"]))
    event_type = events["DebugEvent"]
    if ct.sizeof(event_type) != 176 or event_type.payload.offset != 16:
        raise ValueError("Unexpected debug event ABI")
    scope = execute(LOADER, compare_source(pins), {"trace_child": trace["trace_child"], "event_type": event_type})
    api = scope["api"]
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    template = pe["witness"]("kernel32.dll", "ExitProcess")
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    system = Path(os.environ["SystemRoot"]) / "System32"
    graph, records = {}, []
    for name in targets:
        path = system / name
        raw = path.read_bytes()
        graph[name] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw),
                           directSelectedImports=sorted(set(imports(raw)).intersection(targets)))
    with pe["scratch_directory"](parent) as work:
        api["protect"](work, owner, role, spare, (0x1200A9, 0x1200A9))
        for index, name in enumerate(targets):
            exe = work / f"load-{index}.exe"
            raw = direct["witness"](template, name, 0x800)
            with exe.open("xb") as writer:
                writer.write(raw)
            api["protect"](exe, owner, role, spare, (0x1200A9, 0x1200A9))
            for profile, sids in (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"})):
                with scope["restricted"](sids) as token:
                    plain = scope["process_case"](token, sids, exe, [], work, None)
                    observed = scope["process_case"](token, sids, exe, [], work, None, debug=True)
                code = plain.get("exitCode")
                if not plain.get("restrictedListVerified") or not observed.get("restrictedListVerified"):
                    raise ValueError("Child restricting SID list not verified")
                if code != observed.get("exitCode") or code is None or not observed.get("initialBreakpoint"):
                    raise ValueError(f"Debug result differs: {profile}/{name}")
                if profile == "control" and code != 37:
                    raise ValueError(f"Unexpected control exit: {name}")
                if (profile, name) in expected and code != expected[(profile, name)]:
                    raise ValueError(f"Frozen direct-load exit differs: {profile}/{name}")
                target_mapping = {"name": name, "scope": "system32"} in observed["modules"]
                if not target_mapping:
                    raise ValueError(f"Expected System32 target mapping absent: {profile}/{name}")
                records.append(dict(name=name, profile=profile, exit=code, trace=observed))
            if exe.read_bytes() != raw:
                raise ValueError("Test image changed")
    for name in targets:
        pinned(system / name, graph[name]["sha256"])
    result = dict(schema=plan["schema"], protocolSha256=PROTOCOL, graph=graph, records=records,
                  productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
