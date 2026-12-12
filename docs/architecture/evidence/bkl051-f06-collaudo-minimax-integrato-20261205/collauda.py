import argparse
from hashlib import sha256
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
for name in ("root", "scratch", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
old_pin = "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb"
roster_pin = "a3bec284926083db7d0b52701453a8d70dec2a51132e95ef7ec8afb39d61ba7e"
new_roster = "BKL051-F06-ordine-minimax-esclusioni-20261205/candidata-a.csv"
old_roster = "BKL051-F06-quartetto-con-riconnessione-preservata-20261205/candidata.csv"
assert sha256((args.root / new_roster).read_bytes()).hexdigest() == roster_pin
assert sha256((args.root / old_roster).read_bytes()).hexdigest() == old_pin
pins = {
    "limits": ("BKL051-F06-trigger-limiti-fisici-288-v2-20261205/verifica.py",
               "078286c83abcba3ae49e7e700f9ac23dfb23b4013b9f45721916a83e3e30d4ba"),
    "harness": ("BKL051-F06-trigger-limiti-fisici-288-v2-20261205/collauda.py",
                "a075ec47030fdb42f4c2b3742195aa8aa48f56c1bcb555aba3e2b3b9e68f253e"),
    "combined": ("BKL051-F06-trigger-originali-288-20261205/verifica.py",
                 "b733353f52e441f630ae69912b9ae8aabc37965838c471f148f82b1c9bb8b8b5"),
    "readback": ("BKL051-F06-rilettura-trigger-288-20261205/verifica.py",
                 "abab27e99499ca7e76da83b24685cfae5cde0bd6aec892b68153a209252935d2"),
    "originals": ("BKL051-F06-originali-XISF-288-20261205/verifica.py",
                  "caa2f83c14ca720d5d2a8eb21cb389ca02a86cb4b1ee8a919d131db31640804a"),
    "trigger": ("BKL051-F06-trigger-out-288-20261205/verifica.py",
                "8875de468bf1a4f8841a1030cdc569984cd7e84ea51ebf99047a0ffc2b7b420f"),
}

def replace(text, old, updated):
    assert text.count(old) == 1, old
    return text.replace(old, updated)

def read(name):
    relative, pin = pins[name]
    path = args.root / relative
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin, name
    return raw.decode("utf-8"), str(path)

def load(name):
    text, path = read(name)
    scope = {"__file__": path, "__name__": "f06_minimax_fixture"}
    exec(compile(text, path, "exec"), scope)
    return scope

trigger = load("trigger")
assert trigger["REVIEW_ROSTER"] == old_pin
trigger["REVIEW_ROSTER"] = roster_pin
load_trigger = trigger["load"]
def clock_binding(path, pin):
    original = load_trigger(path, pin)
    if path == trigger["CLOCK"]:
        assert pin == trigger["CLOCK_PIN"]
        return replace(original, old_pin, roster_pin)
    return original
trigger["load"] = clock_binding

originals = load("originals")
assert originals["ROSTER_PIN"] == old_pin
originals["ROSTER_PIN"] = roster_pin
readback = load("readback")
readback["bridge"] = trigger["build"]
verify = load("combined")
original_load = verify["load"]
def combined_dependency(path, pin):
    for name, binding in (("readback", readback), ("originals", originals)):
        relative, known = pins[name]
        if path == args.root / relative:
            assert pin == known
            return binding
    return original_load(path, pin)
verify["load"] = combined_dependency
limits = load("limits")
limit_load = limits["load"]
def limit_dependency(relative, pin):
    if (relative, pin) == pins["combined"]:
        return verify
    return limit_load(relative, pin)
limits["load"] = limit_dependency

def patch_fixture(text):
    text = replace(text, 'verify = runpy.run_path(str(previous.with_name("verifica.py")))', 'verify = bound_verify')
    text = replace(text, old_roster, new_roster)
    line = 'assert marker\naddition = """'
    edited = 'assert marker\ntext = patch_originals(text)\naddition = """'
    text = replace(text, line, edited)
    text = replace(text, '"readback":readback,"bridge":bridge,"limits":limits}',
                   '"readback":readback,"bridge":bridge,"limits":limits,"bound_originals":bound_originals,'
                   '"prior_roster":prior_roster,"roster_pin":roster_pin,"dependency_pins":dependency_pins}')
    anchor = 'report["limitRefusals"]=validations'
    positivity = """
    assert report["evidence"]["rosterSha256"] == roster_pin
    assert report["evidence"]["checkedXisfStreams"] == 288
    try:
        limits["run"](prior_roster,plan_path,log_path,*data_paths,frames_dir,sources,**options)
    except ValueError as exc:
        assert str(exc) in ("REVIEW_ROSTER_PIN", "F06_TRIGGER_BRIDGE_ROSTER_PIN"), str(exc)
        validations["historical_candidate_roster"] = str(exc)
    else:
        raise AssertionError("Previous roster accepted")
    report["limitRefusals"]=validations
    report["fixturePredecessors"]=dependency_pins
"""
    return replace(text, anchor, positivity.strip("\n").lstrip())

def patch_originals(text):
    return replace(text, 'tool=runpy.run_path(str(tool_path))', 'tool=bound_originals')

harness, path = read("harness")
harness = replace(harness, 'limits = runpy.run_path(str(Path(__file__).with_name("verifica.py")))', 'limits = bound_limits')
start = 'exec(compile(text,str(previous),"exec"),{"__file__":str(previous),"limits":limits,"previous":previous})'
finish = ('exec(compile(patch_fixture(text),str(previous),"exec"),'
          '{"__file__":str(previous),"limits":limits,"previous":previous,"bound_verify":bound_verify,'
          '"bound_originals":bound_originals,"patch_originals":patch_originals,"prior_roster":prior_roster,'
          '"roster_pin":roster_pin,"dependency_pins":dependency_pins})')
harness = replace(harness, start, finish)
sys.argv = [path, str(args.root), str(args.scratch), str(args.output)]
exec(compile(harness, path, "exec"), {"__file__":path, "bound_limits":limits, "bound_verify":verify,
     "bound_originals":originals, "patch_fixture":patch_fixture, "patch_originals":patch_originals,
     "prior_roster":args.root / old_roster, "roster_pin":roster_pin,
     "dependency_pins": {name: pin for name,(_,pin) in pins.items()}})