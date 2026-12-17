"""Vary only PE subsystem and console creation mode of the inert test child."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


def main(output):
    root = Path(__file__).parent
    authority = "8a93ffc41112cfcefc6b069a1677e37d037ef72d2ede59fd02f4f0256eefcd5d"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    prior_path = Path("O:/BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209")
    prior = json.loads(pinned(prior_path / "riscontro.json", plan["minimalReceipt"]))
    script = prior_path / "diagnostica.py"
    source = pinned(script, plan["minimalEngine"]).decode()
    source = once(source, plan["minimalProtocol"], authority)
    source = once(source, '    exec(compile(source, str(loader), "exec"), scope)',
                  '    source = source.replace("0x08000004,None,str(work)", "(launch_context() | 4),None,str(work)")\n'
                  '    scope["launch_context"] = launch_context\n'
                  '    exec(compile(source, str(loader), "exec"), scope)')
    source = once(source, '    exec(compile(debug_source, str(debug), "exec"), trace)',
                  '    marker = "    flags = 0x08000000 | 0x00000004 | 0x00000002"\n'
                  '    if debug_source.count(marker) != 1:\n'
                  '        raise ValueError("Frozen debug flags boundary differs")\n'
                  '    debug_source = debug_source.replace(marker, "    flags = launch_context() | 4 | 2")\n'
                  '    trace["launch_context"] = launch_context\n'
                  '    exec(compile(debug_source, str(debug), "exec"), trace)')
    source = once(source, '            raw = witness(library, entry)\n            if raw != witness(library, entry):',
                  '            set_context(spec["contextFlags"])\n'
                  '            raw = subsystem(witness(library, entry), spec["subsystem"])\n'
                  '            if raw != subsystem(witness(library, entry), spec["subsystem"]):')
    source = once(source, '            fixtures[name] = inspect_image(raw, library, entry)',
                  '            fixtures[name] = dict(inspect_image(raw, library, entry),'
                  ' subsystem=spec["subsystem"], contextFlags=spec["contextFlags"])')
    if '0x08000004,None,str(work)' not in pinned(Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py"), plan["loaderSource"]).decode():
        raise ValueError("Frozen plain launch flags boundary differs")
    setting = 0

    def set_context(value):
        nonlocal setting
        if value not in (0, 8, 0x08000000):
            raise ValueError("Unexpected launch context")
        setting = value

    def subsystem(data, value):
        if value not in (2, 3) or data[0xDC:0xDE] != b"\x03\0":
            raise ValueError("Unexpected witness subsystem")
        return data[:0xDC] + bytes((value, 0)) + data[0xDE:]

    scope = dict(__file__=str(root / script.name), __name__="subsystem_matrix",
                 set_context=set_context, launch_context=lambda: setting, subsystem=subsystem)
    exec(compile(source, str(script), "exec"), scope)
    scope["main"](output)
    result = json.loads(output.read_bytes())
    original = prior["fixtures"]["ntdll-exit37.exe"]["sha256"]
    if [
        result["fixtures"][key]["sha256"] == original for key in
        ("ntdll-console-no-window.exe", "ntdll-console-detached.exe", "ntdll-gui-no-interface.exe")
    ] != [True, True, False]:
        raise ValueError("Changing launch flags altered witness bytes or GUI subsystem did not change")
    if result["schema"] != plan["schema"] or result["productionQualified"] or len(result["records"]) != 6:
        raise ValueError("Unexpected subsystem matrix scope")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
