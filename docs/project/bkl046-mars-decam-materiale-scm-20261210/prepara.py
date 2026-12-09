"""Use the frozen renderer to prepare a test launch without dispatching it."""

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


BUNDLE = Path(os.environ["USERPROFILE"])/"Documents/ChatGPT/ADR/BKL046-MARS-DECam-Bootstrap-Padre-V4-20261210"
BUNDLE_PIN = "7cc39a7db6d7f059255a4fcc390f2a1c10540e80d768f9d261d325bd7fe63e09"
BUDGET_SHA = "998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f"


@contextmanager
def prepare(nonce, binding, observe):
    sys.path.insert(0,str(BUNDLE))
    from bootstrap import verified_material, stage

    manifest, raw = verified_material({"launcherSha256":BUNDLE_PIN})
    root = Path("O:/")/("decam-scm-prepared-"+nonce)
    root.mkdir()
    if root.resolve(strict=True)!=root or root.parent!=Path("O:/"):
        raise ValueError("DECAM_MATERIAL_FIXTURE_ROOT")
    core = {key:binding["scope"][key] for key in ("operation","reservation","request","session")}
    directory = root/core["reservation"]
    directory.mkdir()
    try:
        with TemporaryDirectory(prefix="decam-material-code-",dir="O:/") as code:
            package = Path(code)
            stage(package,manifest,raw)
            sys.path[:0] = [str(package)]
            from avvio import FRAGMENT_SHA, write_once
            from profilo import ProfileCustody
            from render import ARMS, DESCRIPTOR_SHA, K_ARCHIVE, PLAN_SHA, canon, expected_material, pinned, render
            from tools.scientific_transients.native_read_locks import NativeReadLocks

            plan_file=package/"piano.json"
            previous_descriptor=package/"descrittore-Gaia-v3.json"
            plan=json.loads(pinned(plan_file,PLAN_SHA))
            descriptor=json.loads(pinned(previous_descriptor,DESCRIPTOR_SHA))
            authority=observe()["renderer"]
            archive=Path("U:/coordinatore-r4-bkl046")
            assets=K_ARCHIVE/"BKL046-MARS-DECam-Custodia-FITS-20261209"
            mars=archive/"MARS-DR2-download"/plan["mars"]["leaf"]
            gaia=archive/"Gaia-DR3-SP-PixInsight-small-1.0.0"
            scratch=K_ARCHIVE/"decam-scratch"/core["reservation"]
            guard=lambda:observe()["renderer"]==authority
            prefs=ProfileCustody(package/"contratto-profilo.json",ordinary=Path(os.environ["APPDATA"])/"Pleiades",
                                 open_locks=NativeReadLocks,observe=guard)
            prefs.acquire()
            try:
                rendered=render(plan_file=plan_file,library_file=package/"libreria.js",
                                review_file=package/"soggetto-scientifico.json",previous_descriptor=previous_descriptor,
                                scope=core,authority=authority,nonce=nonce,invocations={arm:"scm-"+arm for arm in ARMS},
                                directory=directory,scratch=scratch,assets=assets,mars=mars,gaia=gaia,
                                held_material=expected_material(plan,descriptor,assets,mars,gaia),
                                settings_file=package/"settings-candidata.json",fragment_file=package/"decam-fragment.xspd")
                rendered=prefs.bind(rendered)
                rendered["launcher"]["timeBudgetSha256"]=BUDGET_SHA
                assets = {"decam-orion-startup.js":rendered["payload"],"decam-fragment.xspd":rendered["fragment"],
                          "launch-binding.json":canon(rendered["launcher"])}
                if sha256(rendered["fragment"]).hexdigest()!=FRAGMENT_SHA:
                    raise ValueError("DECAM_MATERIAL_FIXTURE_FRAGMENT")
                records=[]
                for leaf,blob in assets.items():
                    target=directory/leaf
                    write_once(target,blob)
                    records.append({"path":target.as_posix(),"byteLength":len(blob),"sha256":sha256(blob).hexdigest()})
                lock=NativeReadLocks(records,guard=guard)
                try:
                    lock.verify()
                    yield
                finally:
                    lock.release()
            finally:
                prefs.release(lambda:True)
    finally:
        for leaf in ("decam-orion-startup.js","decam-fragment.xspd","launch-binding.json"):
            (directory/leaf).unlink(missing_ok=True)
        directory.rmdir()
        root.rmdir()
