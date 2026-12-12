"""Rebind the audited CAL-9560 deployment contract to the G191B2B review bytes."""
from hashlib import sha256
from pathlib import Path
import sys


SOURCE = "551bd37c2327a05faa47404e8a16df0d348803ffcd0ed75a43d4509a9d17a341"
SUBJECT = "deac26f8f2921b62504630b7f3a3a76e5b0ab2b8fa8c50d5b0667ba35a3c219e"
BUNDLE = "b13b327929d0800384c7dd6269368ad107840c032c865befe96b0e7042f12104"
FIXTURE = "5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19"


def main(source, output):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Unverified CAL-9560 deployment verifier")
    code = raw.decode().replace("\r\n", "\n")
    changes = {
        "BKL046_SATURATION_CAL9560_DSG_SHARED_001": "BKL046_G191B2B_9661_DSG_SHARED_001",
        "BKL046_CAL9560_DEPLOYMENT_V1": "BKL046_G191B2B_DEPLOYMENT_V1",
        "BKL046_CAL9560_DEPLOYMENT_TRUST_V1": "BKL046_G191B2B_DEPLOYMENT_TRUST_V1",
        "BKL046_CAL9560_REVIEW_V1": "BKL046_G191B2B_REVIEW_V1",
        "const reviewerRoles=": (
            f"const frozenSubject='{SUBJECT}', frozenBundle='{BUNDLE}', frozenFixture='{FIXTURE}';\n"
            "const reviewerRoles="
        ),
        "  const {startsMs,expiresMs}=descriptor;": (
            "  assert(descriptor.subjectSha256===frozenSubject&&descriptor.reviewArchiveSha256===frozenBundle&&\n"
            "    descriptor.inputManifestSha256===frozenFixture&&actual.reviewArchiveSha256===frozenBundle&&\n"
            "    actual.inputManifestSha256===frozenFixture,'G191_DEPLOY_EXACT_REVIEW_INPUTS');\n"
            "  const {startsMs,expiresMs}=descriptor;"
        ),
        "body.operation===operation&&body.subjectSha256===descriptor.subjectSha256&&": (
            "body.operation===operation&&body.subjectSha256===descriptor.subjectSha256&&\n"
            "      body.reviewArchiveSha256===frozenBundle&&body.inputManifestSha256===frozenFixture&&"
        ),
        "launcherSha256:descriptor.launcherSha256,supervisorPublic": (
            "launcherSha256:descriptor.launcherSha256,reviewArchiveSha256:frozenBundle,\n"
            "    inputManifestSha256:frozenFixture,supervisorPublic"
        ),
    }
    for before, after in changes.items():
        if code.count(before) != 1:
            raise ValueError(f"Different deployment source around {before}")
        code = code.replace(before, after)
    with output.open("xb") as stream:
        stream.write(code.encode())


if __name__ == "__main__":
    main(*(Path(item) for item in sys.argv[1:]))
