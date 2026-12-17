"""Use locally sealed public evidence for every signer instead of cross-role reads."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent
TRANSPORT = ROOT.parent / "BKL046-MARS-DECam-Attestazione-Servizio-R5-20261210/attestazione-servizio.py"
TRANSPORT_PIN = "9a6e3811d4e1598d554938d891a858f911fb62362b39c18ca8799513f2590e58"
VERIFIER_PIN = "989371f0cc285fd92449e87d1cab09f72308274eec055d0d7c679e775b8e1ea1"
BUNDLE_PIN = "a46564cb9dbd5747cf546b66841beaaf1bdc2e5fd588e231fe03a3aba57f9df7"


def pinned(file, expected, limit=None):
    if file.resolve(strict=True) != file or not file.is_file() or file.stat().st_nlink != 1:
        raise ValueError("DECAM_PUBLIC_PROOF_PATH")
    if limit is not None and not 0 < file.stat().st_size <= limit:
        raise ValueError("DECAM_PUBLIC_PROOF_SIZE")
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected or limit is not None and len(raw) > limit:
        raise ValueError("DECAM_PUBLIC_PROOF_PIN")
    return raw


def rules_and_transport():
    scope = {"__name__": "pinned_receipt_attestation_transport", "__file__": str(TRANSPORT)}
    exec(compile(pinned(TRANSPORT, TRANSPORT_PIN, 32768), str(TRANSPORT), "exec"), scope)
    return scope["contract"](), scope


def proof(rules, directory=ROOT):
    node = rules["NODE"]
    pinned(node, rules["NODE_SHA"])
    verifier = directory / "verifica.cjs"
    code = pinned(verifier, VERIFIER_PIN, 16384).decode("utf-8", errors="strict")
    bundle = pinned(directory / "prove-pubbliche.json", BUNDLE_PIN, 8192)
    # Execute the verified bytes. No file name lookup after the verifier is measured.
    code += "\nconsole.log(JSON.stringify(verify(fs.readFileSync(0), process.argv[1])));"
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
    run = subprocess.run([node, "-e", code, rules["TRUST_SHA"]], input=bundle, capture_output=True,
                         timeout=8, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    if run.returncode != 0 or not 0 < len(run.stdout) <= 8192:
        raise ValueError("DECAM_PUBLIC_PROOF_VERIFICATION")
    return json.loads(run.stdout)


def live():
    rules, source = rules_and_transport()
    return source["observe"](rules, source["transport"](rules), lambda: proof(rules))


if __name__ == "__main__":
    print(json.dumps(live(), sort_keys=True))
