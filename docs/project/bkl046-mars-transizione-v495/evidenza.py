"""Verify the exact commissioned evidence before a bootstrap transition."""
from hashlib import sha256
import json
from pathlib import Path
from uuid import UUID

HERE = Path(__file__).parent
DEPOT = HERE.parent
TERMINAL = "61d9d47a0e53e1f09abee864e726db33e0ad2781f17bf61cf6c63d7436174e7a"
RESULT = "55ba8272d70f2cdd3abb58aecb193bf87cf624ca1e7e66d92b286a7a321c929a"
PLAN = "3a04c781f9ba7182e7b6af113d1865a04abf99ef789516e29522dea9039f4ec2"
BOOTSTRAP = "867bf3ff6a4386c9575d1d1f2515249bcd22ce8d535e2ca686b238075e3d39ee"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, expected, limit=65536):
    with path.open("rb") as file:
        raw = file.read(limit + 1)
    need(0 < len(raw) <= limit and digest(raw) == expected, "TRANSITION_SOURCE_PIN")
    return raw


def load(path, pin):
    raw = checked(path, pin)
    scope = {"__file__": str(path), "__name__": "pjsr_transition_evidence"}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def probe_receipt_pin(bootstrap_raw, read_evidence, *, boot_id, active_pin):
    """Call within the transition lock and a verified retained R4 scope."""
    need(digest(bootstrap_raw) == BOOTSTRAP and type(boot_id) is int and boot_id == 24
         and active_pin == ACTIVE, "TRANSITION_BOOTSTRAP_SCOPE")
    bootstrap = json.loads(bootstrap_raw)
    need(bootstrap["bootId"] == boot_id and bootstrap["commissioningTerminalSha256"] == TERMINAL
         and bootstrap["commissioningResultSha256"] == RESULT
         and bootstrap["r4Retained"]["activeSha256"] == active_pin
         and bootstrap["startDuringDeployment"] is False
         and bootstrap["nativeAdmission"] is False and bootstrap["pixInsight"] is False,
         "TRANSITION_BOOTSTRAP_BINDING")

    entry = DEPOT / "BKL046-MARS-ingresso-v490"
    reviews = load(entry / "ingresso.py", "2f3fb7dfe8a2bbb82fbea02e724463d576fcdf84b390a366047cf530e66ac97a")
    plan = reviews["verify_reviews"](PLAN, "2f63048b18b634b92a189d40c7ca003ed5c61558dc2d33fa9c8731050e2e2672",
                                    "f83de3e3c77141b244c5c49b9157112c6a620f05e771017697e46148e118859e")
    contract = load(DEPOT / "BKL046-MARS-ripresa-identita-v486/contratto.py",
                    "3a3f257709e274da3a4fd86c231846d2d891f0e344bf93293f5991f2e93be9b7")
    design = contract["record_candidate"](checked(entry/"ispezione.json", plan["inspectionSha256"], 8192),
                                          checked(entry/"storico.json", plan["historicalAuditSha256"], 8192),
                                          UUID(plan["attempt"]))
    encoded = (json.dumps(design, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    need(digest(encoded) == plan["designSha256"] and design["reservation"] == bootstrap["reservation"]
         and design["attempt"] == bootstrap["commissioningAttempt"], "TRANSITION_DESIGN")
    reader = load(DEPOT / "BKL046-MARS-lettore-v491/verifica_ricevuta.py",
                  "08e94a2cfc164b1bbbf59cd8b92d3edcc18182a3fcf8416961a44b97e4c8952c")
    marker, terminal, report = (read_evidence(name) for name in
                               ("probe-dispatch.json", "probe-terminal.json", "probe-result.json"))
    row = reader["verify"](encoded, marker, terminal, report, terminal_sha256=TERMINAL, service="DSGMarsPjsrIssuer",
                            manifest_sha256="d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146")
    need(row["resultSha256"] == RESULT and row["observedPid"] == 9284, "TRANSITION_PROBE_RESULT")
    return row["terminalSha256"]