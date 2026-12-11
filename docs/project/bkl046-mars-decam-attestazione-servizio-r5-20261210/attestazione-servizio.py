"""Read the public owner attestation from GitHub without interactive credentials."""
from hashlib import sha256
import json
from pathlib import Path
import ssl
import subprocess
import sys
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "BKL046-MARS-DECam-Attestazione-V4-20261210/attestazione.py"
OLD_PIN = "98e3e5b3da1779696ac43812592807623107ddd6f1784eee2d845825df675c52"
VERIFY_PIN = "e907f9f751b3afd90854234105fbd119e87f3124f78b16d17c61cd711015bfd7"
ORIGIN = "https://api.github.com"
MAX_RESPONSE = 2 * 1024 * 1024
MAX_PAGES = 10
PAGE_SIZE = 100


def need(test, label):
    if not test:
        raise ValueError(label)


def pinned(source, pin):
    raw = source.read_bytes()
    need(sha256(raw).hexdigest() == pin, "DECAM_SERVICE_TRUST_DEPENDENCY")
    return raw


def contract():
    raw = pinned(OLD, OLD_PIN)
    namespace = {"__name__": "pinned_owner_attestation", "__file__": str(OLD)}
    exec(compile(raw, str(OLD), "exec"), namespace)
    return namespace


class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("DECAM_SERVICE_TRUST_REDIRECT")


def transport(rules):
    api = "/" + rules["API"]
    pull = f"{api}/pulls/{rules['PULL_NUMBER']}"
    content = f"{api}/contents/{rules['TRUST_PATH']}?{urlencode({'ref': rules['TRUST_COMMIT']})}"
    comments = f"{api}/issues/{rules['PULL_NUMBER']}/comments"
    pages = {f"{comments}?{urlencode({'per_page': PAGE_SIZE, 'page': page})}"
             for page in range(1, MAX_PAGES+1)}
    permitted = {pull, content, *pages}
    opener = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context()), RefuseRedirect())

    def request(resource):
        need(resource in permitted, "DECAM_SERVICE_TRUST_RESOURCE")
        url = ORIGIN + resource
        query = Request(url, method="GET", headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "DSG-BKL046-Service-Trust",
        })
        with opener.open(query, timeout=8) as response:
            need(response.geturl() == url and response.status == 200 and
                 response.headers.get_content_type() == "application/json", "DECAM_SERVICE_TRUST_HTTP")
            body = response.read(MAX_RESPONSE+1)
        need(0 < len(body) <= MAX_RESPONSE, "DECAM_SERVICE_TRUST_RESPONSE_LIMIT")
        return json.loads(body.decode("utf-8", errors="strict"))

    return request


def commissioned(rules):
    node = rules["NODE"]
    source = rules["SOURCE"] / "verifica.cjs"
    pinned(node, rules["NODE_SHA"])
    pinned(source, VERIFY_PIN)
    run = subprocess.run([node, source, rules["INSTALLED"]], stdin=subprocess.DEVNULL,
                         capture_output=True, timeout=8)
    need(run.returncode == 0 and 0 < len(run.stdout) <= 8192, "DECAM_SERVICE_TRUST_LOCAL_PROOF")
    return json.loads(run.stdout)


def observe(rules, request, proof):
    api = "/" + rules["API"]
    pull_url = f"{api}/pulls/{rules['PULL_NUMBER']}"
    comment_url = f"{api}/issues/{rules['PULL_NUMBER']}/comments"
    pull = request(pull_url)
    rules["check_pull"](pull)
    need(pull["base"]["repo"]["private"] is False, "DECAM_SERVICE_TRUST_VISIBILITY")
    count = pull["comments"]
    need(type(count) is int and 0 <= count < MAX_PAGES*PAGE_SIZE, "DECAM_SERVICE_TRUST_PAGE_LIMIT")
    content = f"{api}/contents/{rules['TRUST_PATH']}?{urlencode({'ref': rules['TRUST_COMMIT']})}"
    remote = request(content)
    local = pinned(rules["SOURCE"] / "trust-candidato.json", rules["TRUST_SHA"])
    rules["check_trust"](remote, local, proof())
    comments = {}
    for page in range(1, 2+count//PAGE_SIZE):
        query = f"{comment_url}?{urlencode({'per_page': PAGE_SIZE, 'page': page})}"
        rows = request(query)
        need(type(rows) is list and len(rows) == min(PAGE_SIZE, count-(page-1)*PAGE_SIZE),
             "DECAM_SERVICE_TRUST_COMMENT_COVERAGE")
        for comment in rows:
            key = comment["id"]
            need(type(key) is int and key > 0 and key not in comments, "DECAM_SERVICE_TRUST_COMMENT_ID")
            comments[key] = comment
    checked = request(pull_url)
    rules["check_pull"](checked)
    need((checked["comments"], checked["updated_at"], checked["base"]["repo"]["private"]) ==
         (count, pull["updated_at"], False), "DECAM_SERVICE_TRUST_PULL_DRIFT")
    comment = rules["owner_attestation"](comments.values())
    return {"schema": "BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1", "repositoryId": rules["REPOSITORY_ID"],
            "pullId": rules["PULL_ID"], "trustSha256": rules["TRUST_SHA"], "commit": rules["TRUST_COMMIT"],
            "gitBlob": rules["TRUST_BLOB"], "localAndPublishedTrustMatch": True, "selfProofsVerified": 5,
            "ownerComment": comment, "status": "ATTESTED" if comment else "PENDING_OWNER_ATTESTATION",
            "admissionRequested": False}


def live():
    rules = contract()
    return observe(rules, transport(rules), lambda: commissioned(rules))


if __name__ == "__main__":
    try:
        need(len(sys.argv) == 1, "DECAM_SERVICE_TRUST_ARGUMENTS")
        print(json.dumps(live(), sort_keys=True))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError) as error:
        label = str(error)
        print(label if label.startswith("DECAM_") else "DECAM_SERVICE_TRUST_FAILED", file=sys.stderr)
        raise SystemExit(13)