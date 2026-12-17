"""Extend the pinned G191B2B replica with a same-lease, same-signer launch preflight."""

import argparse
from hashlib import sha256
from pathlib import Path


REPLAY_PIN = "78b9bba9783bb686c83eced7119bf79c7217606296aab0a1f56f8f360934eff7"
ENTRY_PIN = "35b75a78c0be7d8c05bc875f604cb439853ae3de0d6f9656433fe83a8645f9df"


def substitute(text, left, right):
    if text.count(left) != 1:
        raise ValueError(f"Upstream replay boundary differs: {left[:90]}")
    return text.replace(left, right, 1)


READY = '''
def authorize_window(case, guard, ready, state, trust_file, trust_pin, request_id, corrupt):
    if pin(trust_file.read_bytes()) != trust_pin:
        raise ValueError("Issuer trust bytes changed")
    entry_path = preflight_kit / "real-guardian-preflight.py"
    raw = entry_path.read_bytes()
    if pin(raw) != ENTRY_PIN:
        raise ValueError("Archived preflight helper differs")
    ns = {"__name__": "pinned_preflight_fixture"}
    exec(compile(raw, str(entry_path), "exec"), ns)
    javascript = ns["adapt_harness"](preflight_kit, ready, guard.pid, state)
    javascript = javascript.replace("51515151-5151-4151-9151-515151515151", request_id)
    javascript = rewrite(javascript,
        'const pub=role=>keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64");',
        'const issuerTrust=JSON.parse(fs.readFileSync(process.argv[6]));\\n'
        'const pub=role=>role==="supervisor"?issuerTrust.supervisorPublic:'
        'keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64");')
    javascript = rewrite(javascript,
        'verifiedR4Ready:true,nativePermissionExercised:false',
        'verifiedR4Ready:true,nativePermissionExercised:false,binding,supervisorPublic:result.supervisorPublic')
    if corrupt:
        javascript = rewrite(javascript, 'const result=prepareLaunch(options);',
            'options.binding={...binding,admissionBindingSha256:"0".repeat(64)};'
            'const result=prepareLaunch(options);')
    script = case/"preflight.cjs"
    script.write_text(javascript, encoding="utf-8", newline="\\n")
    staging = case/"preflight-files"
    staging.mkdir()
    result = subprocess.run([str(x) for x in (node,script,preflight_kit,renderer,subject,staging,trust_file)],
                            capture_output=True,timeout=20)
    if corrupt:
        assert result.returncode != 0 and b"ADMISSION_BINDING_PIN" in result.stderr
        return None
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
    record = json.loads(result.stdout)
    assert record["verifiedR4Ready"] and record["binding"]["reservation"] == ready["reservation"]
    assert record["binding"]["requestId"] == request_id
    assert record["supervisorPublic"] == json.loads(trust_file.read_bytes())["supervisorPublic"]
    return record["binding"]
'''


def build(raw, preflight_pin):
    if sha256(raw).hexdigest() != REPLAY_PIN:
        raise ValueError("Replica replay differs")
    text = raw.decode().replace("\r\n", "\n")
    text = substitute(text, "coordinator,node,consumer=argv[3:]",
                      "coordinator,node,consumer,preflight_kit,renderer,subject=argv[3:]")
    text = substitute(text, "c['serve_bound']('BKL-046',sys.argv[2],Path(sys.argv[3]),lambda:[],os.getppid)",
                      "c['serve']('BKL-046',sys.argv[2],state=Path(sys.argv[3]))")
    text = substitute(text, "\nresults={}\n", "\nENTRY_PIN=" + repr(preflight_pin) + "\n"
                      + "def rewrite(text,left,right):\n"
                        "    assert text.count(left)==1\n    return text.replace(left,right,1)\n"
                      + READY + "\nresults={}\n")
    text = substitute(text, 'for mode in ("bound","missing-original"):',
                      'for mode in ("bound","missing-original","changed-preflight"):')
    text = substitute(text,
        '    BINDING.update(requestId=str(uuid4()),reservation=ready["reservation"],subjectSha256="d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c")\n',
        '    request_id=str(uuid4())\n'
        '    BINDING.update(requestId=request_id,reservation=ready["reservation"],subjectSha256=pin(subject.read_bytes()))\n')
    text = substitute(text, '    scope={k:v for k,v in BINDING.items() if k!="originalParent"}',
        '''    trust=case/"trust.json"
    issuer=subprocess.Popen([str(node),str(base/"issuer-harness.cjs"),sys.executable,str(base/"observe.py"),
                             str(trust),BINDING["subjectSha256"]],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        crypto_ready=recv(issuer)
        assert crypto_ready["status"]=="ISSUER_READY"
        verified=authorize_window(case,guard,ready,state,trust,crypto_ready["trustSha256"],request_id,
                                  mode=="changed-preflight")
        if verified is None:
            issuer.stdin.close()
            issuer.wait(timeout=10)
            guard.stdin.close()
            assert guard.wait(timeout=10)!=0 and active.read_bytes()==active_bytes
            assert not original.exists() and not released.exists() and not (case/"command.txt").exists()
            results[mode]=dict(held=True,preflightRejected=True,witnessStarted=False)
            continue
        assert verified.pop("operation")==operation
        assert pin(trust.read_bytes())==crypto_ready["trustSha256"]
        BINDING.update(verified)
    except BaseException:
        issuer.stdin.close()
        issuer.wait(timeout=10)
        guard.stdin.close()
        guard.wait(timeout=10)
        raise
    scope={k:v for k,v in BINDING.items() if k!="originalParent"}''')
    text = substitute(text, '''
        trust=case/"trust.json"
        issuer=subprocess.Popen([str(node),str(base/"issuer-harness.cjs"),sys.executable,str(base/"observe.py"),
                                 str(trust),scope["subjectSha256"]],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            crypto_ready=recv(issuer)
            assert crypto_ready["status"]=="ISSUER_READY"
''', '''
        try:
            assert pin(trust.read_bytes())==crypto_ready["trustSha256"]
''')
    text = substitute(text, "        close_fixture(parent.child)\n",
        "        close_fixture(parent.child)\n"
        "        if issuer.poll() is None:\n"
        "            if not issuer.stdin.closed: issuer.stdin.close()\n"
        "            issuer.wait(timeout=10)\n")
    text = substitute(text, "realR4Replica=True,ephemeralSigner=True,pixInsightStarted=False",
                      "realR4Replica=True,genuineProcessInventory=True,sameLeasePreflight=True,"
                      "samePreflightAndTicketSigner=True,ephemeralSigner=True,pixInsightStarted=False")
    compile(text, "<generated replay>", "exec")
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("upstream", "preflight", "output"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    observed_pin = sha256(args.preflight.read_bytes()).hexdigest()
    if observed_pin != ENTRY_PIN:
        raise ValueError("Preflight helper differs")
    result = build(args.upstream.read_bytes(), observed_pin)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(result)
