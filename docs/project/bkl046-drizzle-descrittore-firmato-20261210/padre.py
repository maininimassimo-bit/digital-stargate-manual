"""Supply the original parent with signed review and canonical R4 evidence."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

NODE_INPUT = r"""
const assert=require('node:assert/strict');
const crypto=require('node:crypto'), fs=require('node:fs');
const q=JSON.parse(fs.readFileSync(0,'utf8'));
const src=Buffer.from(q.source,'base64');
assert.equal(crypto.createHash('sha256').update(src).digest('hex'),q.sourceSha256);
const m={exports:{}};
new Function('module','require',src.toString('utf8'))(m,require);
process.stdout.write(JSON.stringify(m.exports.verifyAuthority(q.directory,q.trusted)));
"""


def pinned(filename, expected):
    raw = Path(filename).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("parent dependency pin differs")
    return raw


def signed_review(policy, node, verifier):
    from base64 import b64encode

    pinned(node, policy["nodeSha256"])
    source = pinned(verifier, policy["verifierSha256"])
    fields = ("trustSha256", "subjectSha256", "descriptorSha256", "providerSha256",
              "r4ManifestSha256", "providerEnrollmentSha256")
    request = dict(source=b64encode(source).decode("ascii"), sourceSha256=policy["verifierSha256"],
                   directory=policy["reviewDirectory"], trusted={key:policy[key] for key in fields})
    result = subprocess.run([str(node), "-e", NODE_INPUT], input=json.dumps(request).encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=8, creationflags=subprocess.CREATE_NO_WINDOW, check=False,
                            env={k:v for k,v in os.environ.items() if k.upper() not in {"NODE_OPTIONS","NODE_PATH"}})
    if result.returncode != 0 or not 0 < len(result.stdout) <= 8192:
        raise ValueError("signed launcher authority unavailable")
    return json.loads(result.stdout)


def run_original_parent(directory, expected, policy, *, modules, node, verifier, observe_console):
    """Keep the canonical authority open through creation and supervision."""
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise ValueError("native layout host differs")
    if policy["subjectSha256"] != expected["subjectSha256"]:
        raise ValueError("parent and reviewed subject differ")
    if policy["r4ManifestSha256"] != modules["admission"].PINS["MANIFEST-R4.json"]:
        raise ValueError("review does not bind installed R4")

    subject_raw = pinned(policy["subjectFile"], expected["subjectSha256"])
    subject = json.loads(subject_raw)
    if (subject["operation"] != expected["operation"] or subject["providerSha256"] != policy["providerSha256"]
            or subject["r4ManifestSha256"] != policy["r4ManifestSha256"]):
        raise ValueError("reviewed parent package differs")
    root = Path(policy["subjectFile"]).parent
    pins = {role:(str(root/row["path"]), row["sha256"]) for role,row in subject["sources"].items()}
    if not all((root/row["path"]).is_relative_to(root) and ".." not in Path(row["path"]).parts
               and not Path(row["path"]).is_absolute() for row in subject["sources"].values()):
        raise ValueError("PJSR preparation source outside package")

    def review():
        return signed_review(policy, node, verifier)

    review()  # Resolve authentic approval before opening any launch-process handles.
    collector = modules["collector"]
    r4 = modules["r4"]
    observer = collector.ProcessObservers(r4.toolhelp)
    with modules["admission"].canonical_authority(
        expected, observer, collector.read_records, collector.read_stable,
    ) as observe_lease:
        prepared, config = modules["prepare"].prepare(
            directory, dict(subject, subjectSha256=expected["subjectSha256"]), expected, pins,
            verify_review=review, verify_lease=observe_lease, read_stable=collector.read_stable,
            render=modules["render"].render)
        config.update(node=str(node), python=subject["python"], helpers=str(root/subject["helpers"]))
        binding = json.loads(pinned(directory/"layout-binding.json",config["bindingSha256"]))
        def runtime():
            for filename, pin in subject["runtimePins"].items():
                pinned(filename, pin)
            for leaf, key in (("endpoint.cjs","endpointSha256"),("endpoint-config.json","endpointConfigSha256"),
                             ("drizzle-layout.js","sourceSha256")):
                pinned(directory/leaf, binding[key])
            pinned(directory/"layout-binding.json",config["bindingSha256"])
            pinned(config["authorityServer"],binding["authorityServerSha256"])
            return True

        process = modules["launcher"].start_owned_layout(
            directory, prepared, observe_review=review, observe_lease=observe_lease,
            read_stable=collector.read_stable, verify_runtime=runtime,
            precreate=lambda: modules["memory"].require_host_reserves("PARENT_IMMEDIATELY_BEFORE_NATIVE_CREATE"),
            observe_pixinsight=r4.scan_pixinsight,
        )
        return modules["session"].supervise_layout(process, directory, prepared, config,
            modules=modules, observe_lease=observe_lease, signed_review=review, observe_console=observe_console)
