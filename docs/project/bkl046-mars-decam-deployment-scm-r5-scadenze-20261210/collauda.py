"""Verify issuance and consumption across the two rebuilt ZIPs in a replica."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pacchetto import HERE, BASE, PREFIX, OPERATOR, build


NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
SOURCE = BASE / (PREFIX + "Mandato-SCM-R5-20261210") / "collauda-mandato.cjs"
SUBJECT = BASE / (PREFIX + "Bootstrap-Padre-V4-R2-20261210") / "manifest-candidato.json"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"REPLICA_PIN {path.name}")
    return raw


def main():
    manifest, archive = build()
    if (HERE / "manifest-runtime.json").read_bytes() != manifest or (
            HERE / "deployment-runtime.zip").read_bytes() != archive:
        raise ValueError("REPLICA_DEPLOYMENT_DRIFT")
    pinned(NODE, "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484")
    oracle = pinned(SOURCE, "0038e42ae92f51e298ad1e12a483032e9a3483433e4c8e68451cf993d609cd8b")
    code = oracle.decode("utf8").replace("\r\n", "\n")
    with TemporaryDirectory(prefix="DSG-Deployment-R5-Scadenze-") as directory:
        root = Path(directory)
        deploy = root / "deploy"
        installed = root / "operator"
        with ZipFile(HERE / "deployment-runtime.zip") as bundle:
            bundle.extractall(deploy)
        runtime = deploy / OPERATOR / "runtime.zip"
        pinned(runtime, "df2aa14bf30e68b1524da194e25d57120dfcf64c78c818599b7f5a8c091d67e6")
        with ZipFile(runtime) as bundle:
            bundle.extractall(installed)
        operator = (deploy / OPERATOR).as_posix()
        mandate = (deploy / (PREFIX + "Mandato-SCM-R5-20261210") / "mandato.cjs").as_posix()
        replacements = (
            ("../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/verifica-richiesta.cjs",
             operator + "/verifica-richiesta.cjs", 2),
            ("path.join(__dirname, '" +
             "../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/dispatcher.py')",
             json.dumps(operator + "/dispatcher.py"), 1),
            ("path.join(__dirname, '" + operator + "/verifica-richiesta.cjs')",
             json.dumps(operator + "/verifica-richiesta.cjs"), 1),
            ("require('./mandato.cjs')", f"require({json.dumps(mandate)})", 1),
            ("    assert.equal(verified.handoffSha256,hash(handoff));",
             """    assert.equal(verified.handoffSha256,hash(handoff));
    const body=JSON.parse(Buffer.from(JSON.parse(received.request).job,'base64')).body;
    assert(body.expiresAtMs-body.notBeforeMs<=60000);
    assert.equal(verified.authorityExpiresAtMs,
        Math.min(JSON.parse(inputs.ownerRaw).body.expiresAtMs,JSON.parse(inputs.enrollmentRaw).body.expiresAtMs));""", 1),
            ("    fs.rmdirSync(work);", "    if (!fs.readdirSync(work).length) fs.rmdirSync(work);", 1),
        )
        for before, after, count in replacements:
            if code.count(before) != count:
                raise ValueError("REPLICA_ORACLE_DRIFT")
            code = code.replace(before, after)
        code = "(function(require,__dirname){\n" + code + "\n})" + (
            "(require('node:module').createRequire(" + json.dumps(str(SOURCE)) +
            "), " + json.dumps(str(SOURCE.parent)) + ");")
        result = subprocess.run([NODE, "-", SUBJECT, installed], input=code, encoding="utf-8",
                                capture_output=True, timeout=30, check=False)
        if result.returncode:
            raise RuntimeError(result.stderr)
        report = json.loads(result.stdout)
        if not (report["generatedJobVerifiedByR5"] and report["replayRefusedAcrossIssuerInstances"] and
                report["productionEntrypointRejectedFixtureTrust"]):
            raise ValueError("REPLICA_ORACLE_INCOMPLETE")
        report.update({"deploymentPackageSha256": sha256(archive).hexdigest(),
                       "separateAuthorityDeadlineFromSignedChain": True,
                       "maximumDispatchWindowMs": 60000})
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
