"""Prepare one private layout run after the parent has verified R4 and deployment."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets

OPERATION = "BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"
CONFIG_LINE = b'const spec=JSON.parse(fs.readFileSync(path.join(__dirname,"endpoint-config.json")));'


def digest(data):
    return sha256(data).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def prepare(directory, reviewed, expected, pins, *, verify_review, verify_lease, read_stable, render):
    need(directory.is_absolute() and directory.parent == Path("O:/")
         and re.fullmatch(r"BKL046-Drizzle-pipe-smoke-[A-Za-z0-9-]+", directory.name),
         "private layout directory required")
    need(expected["operation"] == OPERATION and reviewed["subjectSha256"] == expected["subjectSha256"],
         "preparation scope differs")
    need(all(re.fullmatch(r"[a-f0-9]{64}", expected[key]) for key in
             ("subjectSha256", "descriptorSha256")), "invalid preparation pin")
    review = verify_review()
    need(review["subjectSha256"] == expected["subjectSha256"] and
         review["operation"] == OPERATION and
         all(review[key] is True for key in ("arbApproved","rqApproved","deploymentAuthenticated")),
         "exact review required before preparation")
    lease = verify_lease()
    need(lease["canonicalR4"] is True and all(lease[key] == expected[key] for key in
         ("reservation","operation","parentPid","parentCreationFiletime")), "original R4 lease required before preparation")

    def authorization_unchanged():
        need(verify_review() == review and verify_lease() == lease, "preparation authority changed")

    def source(role):
        file, pin = pins[role]
        raw, _ = read_stable(Path(file), limit=131072)
        need(digest(raw) == pin, "preparation input changed: " + role)
        return raw

    nonce = secrets.token_hex(32)
    roles = ("capture","runtime","client","smoke","publisher","host")
    script = render(directory.as_posix(), nonce, expected["descriptorSha256"],
                    {role:pins[role] for role in roles})
    config = {}
    for role in ("announce","handoff","channel","transport"):
        source(role)
        file, pin = pins[role]
        config[role+"Path"] = str(Path(file))
        config[role+"Pin"] = pin
    cfg = encode(config)
    endpoint = source("endpoint")
    need(endpoint.count(CONFIG_LINE) == 1, "unexpected endpoint configuration expression")
    replacement = (b'const configBytes=fs.readFileSync(path.join(__dirname,"endpoint-config.json"));\n'
                   b'assert.equal(sha(configBytes),"' + digest(cfg).encode() + b'","endpoint config changed");\n'
                   b'const spec=JSON.parse(configBytes);')
    endpoint = endpoint.replace(CONFIG_LINE, replacement)
    authority = source("authority")
    binding = dict(reservation=expected["reservation"], launchNonce=nonce, operation=OPERATION,
                   subjectSha256=expected["subjectSha256"], descriptorSha256=expected["descriptorSha256"],
                   parentPid=expected["parentPid"], parentCreationFiletime=expected["parentCreationFiletime"],
                   endpointSha256=digest(endpoint), sourceSha256=digest(script),
                   endpointConfigSha256=digest(cfg), authorityServerSha256=digest(authority))
    envelope = encode(binding)
    authorization_unchanged()
    directory.mkdir()
    (directory/"temp").mkdir()
    (directory/"output").mkdir()
    for leaf, data in (("endpoint.cjs",endpoint),("endpoint-config.json",cfg),
                       ("drizzle-layout.js",script),("layout-binding.json",envelope)):
        path = directory/leaf
        with path.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        need(read_stable(path, limit=131072)[0] == data, "prepared bytes changed: " + leaf)
    authorization_unchanged()
    return dict(expected,sourceSha256=binding["sourceSha256"]), dict(
        launchNonce=nonce,bindingSha256=digest(envelope),helperSha256=binding["endpointSha256"],
        authorityServer=str(pins["authority"][0]))
