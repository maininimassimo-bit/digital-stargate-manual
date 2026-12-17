"""Use the immutable G191 review subject as the renderer and launch identity."""
from hashlib import sha256
from pathlib import Path
import sys


SUBJECT = "deac26f8f2921b62504630b7f3a3a76e5b0ab2b8fa8c50d5b0667ba35a3c219e"
FACTORY = "1a5c2099a519df522a27cb2c83710a2368654ea1a3a50c82f4ee97fea9913abb"
STARTUP = "c18df27f6bdeab8caad788766e73cfa1b5328df1e90b78bd508a63fcab9523b0"


def build(path, pin, replacements, out):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Unverified module {path.name}")
    text = raw.decode().replace("\r\n", "\n")
    for before, after in replacements:
        if text.count(before) != 1:
            raise ValueError(f"Different source around {before}")
        text = text.replace(before, after)
    with out.open("xb") as stream:
        stream.write(text.encode())


def main(renderer, startup, target):
    build(renderer, FACTORY, (
        ("  const subject=JSON.parse(subjectBytes);",
         "  const subject=JSON.parse(subjectBytes);\n"
         f"  assert(subjectSha256==='{SUBJECT}','G191_RENDER_REVIEW_SUBJECT_PIN');"),
        ("subject.scope==='BKL046_G191B2B_NATIVE_RENDER_CANDIDATE'",
         "subject.schema==='BKL046_G191B2B_REVIEW_SUBJECT_V1'&&subject.requiredPixInsightBuild===1719"),
        ("    subject.inputManifestSha256==='5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19'",
         "    subject.members['fixture/fixture.zip'].sha256==='632f61e66f42e5812815632c1b85ea4017c39296d74ab0db83069871c8275d9b'"),
        ("    const raw=modules[name];",
         "    const raw=modules[name], reviewed=subject.members['renderer/'+name];\n"
         "    assert(reviewed&&Buffer.isBuffer(raw)&&reviewed.bytes===raw.length,'G191_RENDER_REVIEW_MEMBER');"),
        ("      hex.test(subject.memberSha256[name])&&sha(raw)===subject.memberSha256[name]",
         "      hex.test(reviewed.sha256)&&sha(raw)===reviewed.sha256"),
        ("pins[name]=subject.memberSha256[name];", "pins[name]=reviewed.sha256;"),
    ), target/"source_factory.cjs")
    build(startup, STARTUP, (
        ("function verifyLaunch({argv,runDir,rendered,binding})",
         "function verifyLaunch({argv,runDir,rendered,binding,supervisorPublic,nodeSha256})"),
        ("  assert(sha(rendered.descriptorBytes)===rendered.descriptorSha256&&",
         "  assert(sha(rendered.descriptorBytes)===rendered.descriptorSha256&&\n"
         "    descriptor.schema==='BKL046_G191B2B_GENERATED_DESCRIPTOR_V1'&&\n"
         "    binding.operation==='BKL046_G191B2B_9661_DSG_SHARED_001'&&\n"
         f"    binding.subjectSha256==='{SUBJECT}'&&"),
        ("  for(const member of ['ticket.json','ticket.ready','claims']){",
         "  assert(descriptor.runtime.nodeSha256===nodeSha256,'G191_START_NODE_BINDING');\n"
         "  const trustRaw=readExact(descriptor.policy.trustFile,8192);\n"
         "  const trust=JSON.parse(trustRaw);\n"
         "  assert(sha(trustRaw)===descriptor.policy.trustSha256&&\n"
         "    trust.schema==='BKL046_G191B2B_BOOTSTRAP_ROLE_TRUST_V1'&&\n"
         "    trust.subjectSha256===binding.subjectSha256&&trust.supervisorPublic===supervisorPublic,\n"
         "    'G191_START_SUPERVISOR_BINDING');\n"
         "  for(const member of ['ticket.json','ticket.ready','claims']){"),
    ), target/"startup-check.cjs")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
