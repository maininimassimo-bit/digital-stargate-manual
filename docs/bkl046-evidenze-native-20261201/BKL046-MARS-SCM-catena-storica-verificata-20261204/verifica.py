from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import winreg

HERE = Path(__file__).parent
ROOT = HERE.parent
INVENTORY = Path("O:/BKL046-MARS-SCM-inventario-amministrativo-20261204/ambito-ricevute-110ade43902b466985aeae4a9344a1b0.json")
INVENTORY_PIN = "0394ef9532f8e2f3652e24f678512082f4df006c1e38486bd7321ea31bbdcf50"
ARCHIVE = ROOT/"BKL046-MARS-riscontro-reale-v493"
RELOCATED = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control.probe-bdb77fdc16f34fe98136f290772768da")
SCM_SOURCE = ROOT/"BKL046-MARS-SCM-riconciliazione-intento-20261204/verifica.py"
SCM_SOURCE_PIN = "1362e5d3cdf86e91223f0c465235daede984478e496964403e978d22ed43d939"
VERIFY = ROOT/"BKL046-MARS-transizione-v495/evidenza.py"
VERIFY_PIN = "ffce3e82ec613bfc689455634c43a73317b5b9e13660c003b1b156c20d0c8155"
REGISTRY = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
OLD = "4cbfc473-7bd6-4314-a58c-92728127a9e8"
CURRENT = "fe07f35f-ab77-430a-87b7-a529f2187768"
OLD_ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
CURRENT_ACTIVE = "dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9"
MARKER = "f63d3fa8342c785c507d9c4d0afb204a0e60aa888ef2ce653d85be9f71d1a890"
TERMINAL = "61d9d47a0e53e1f09abee864e726db33e0ad2781f17bf61cf6c63d7436174e7a"
RESULT = "55ba8272d70f2cdd3abb58aecb193bf87cf624ca1e7e66d92b286a7a321c929a"
INTENT = "df05fe24426141f2cb759a66bf43bcfcace370c6ccb339575f0d75344eab9fda"
BOOTSTRAP_PIN = "867bf3ff6a4386c9575d1d1f2515249bcd22ce8d535e2ca686b238075e3d39ee"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def checked(path, expected):
    info=path.lstat()
    need(0<info.st_size<=65536 and not getattr(info,"st_file_attributes",0)&1024,"FILE_SCOPE")
    raw=path.read_bytes()
    after=path.lstat()
    need(sha256(raw).hexdigest()==expected and (info.st_ino,info.st_dev,info.st_mtime_ns,info.st_size)
         == (after.st_ino,after.st_dev,after.st_mtime_ns,after.st_size),"READ_PIN")
    return raw


def main():
    report=Path(sys.argv[1])
    protected=json.loads(checked(INVENTORY,INVENTORY_PIN))
    scopes=protected["decision"]["legacyScope"]
    need(protected["serviceStopped"] and protected["bootId"]==24 and protected["canonicalSha256"]==CURRENT_ACTIVE
         and protected["records"]["dispatch"]["sha256"]==MARKER
         and protected["records"]["terminal"]["sha256"]==TERMINAL
         and scopes["dispatch"]["scope"]["reservation"]==scopes["terminal"]["scope"]["reservation"]==OLD,
         "PROTECTED_READ_SCOPE")
    checked(SCM_SOURCE,SCM_SOURCE_PIN)
    observer=runpy.run_path(str(SCM_SOURCE))
    live=observer["gather"]()
    need(live["canonical"]["reservation"]==CURRENT and live["canonical"]["activeSha256"]==CURRENT_ACTIVE
         and live["canonical"]["bootId"]==24 and live["workerHistoricalDisposition"]["reservation"]==OLD
         and live["workerHistoricalDisposition"]["recordNtfsIdentitiesMatch"]
         and live["serviceState"]["state"]==1 and live["serviceState"]["pid"]==0,"CURRENT_SCOPE")
    control=checked(RELOCATED/"start-intent.json",INTENT)
    intent=json.loads(control)
    need(intent["activeSha256"]==OLD_ACTIVE and intent["service"]=="DSGMarsPjsrIssuer","RELOCATED_INTENT_SCOPE")
    archived=checked(ARCHIVE/"probe-result.json",RESULT)
    relocated=checked(RELOCATED/"probe-output/probe-result.json",RESULT)
    need(archived==relocated,"RELOCATED_RESULT_DIFFERS")
    inputs={"probe-dispatch.json":checked(ARCHIVE/"probe-dispatch.json",MARKER),
            "probe-terminal.json":checked(ARCHIVE/"probe-terminal.json",TERMINAL),
            "probe-result.json":relocated}
    bootstrap=checked(ROOT/"BKL046-MARS-bootstrap-v494/tentativo.json",BOOTSTRAP_PIN)
    checked(VERIFY,VERIFY_PIN)
    validate=runpy.run_path(str(VERIFY))["probe_receipt_pin"]
    need(validate(bootstrap,inputs.__getitem__,boot_id=24,active_pin=OLD_ACTIVE)==TERMINAL,
         "HISTORICAL_RECEIPT_UNVERIFIED")
    rejections={}
    for label,boot,active,mutated in (
        ("current-reservation",24,CURRENT_ACTIVE,None),("other-boot",25,OLD_ACTIVE,None),
        ("modified-dispatch",24,OLD_ACTIVE,"probe-dispatch.json"),
        ("modified-terminal",24,OLD_ACTIVE,"probe-terminal.json"),
        ("modified-result",24,OLD_ACTIVE,"probe-result.json")):
        try:
            altered=dict(inputs)
            if mutated:
                altered[mutated]=altered[mutated]+b" "
            validate(bootstrap,altered.__getitem__,boot_id=boot,active_pin=active)
        except ValueError as exc:
            rejections[label]=str(exc)
        else:
            raise ValueError(f"Scope guard accepted {label}")
    need(json.loads(checked(REGISTRY/"active.json",CURRENT_ACTIVE))["reservation"]==CURRENT
         and observer["gather"]()==live,"POST_READ_DRIFT")
    result={"schema":"BKL046_MARS_HISTORICAL_SCM_CHAIN_VERIFIED_V1","inventorySha256":INVENTORY_PIN,
            "historicalReservation":OLD,"currentReservation":CURRENT,
            "historicalTerminalSha256":TERMINAL,"historicalDispatchSha256":MARKER,
            "historicalResultSha256":RESULT,"relocatedIntentSha256":INTENT,
            "protectedHashesMatchArchive":True,"relocatedResultMatchesArchive":True,
            "historicalCommissioningObserved":True,"oldWorkerMatchesHistoricalDisposition":True,
            "bootId":24,"serviceStopped":True,"freshIssuerReceiptForCurrentReservation":False,
            "rejections":rejections,"registryWritten":False,"serviceStarted":False,
            "pixInsightInputSent":False,"dispatchAuthorized":False,"recoveryAuthorized":False}
    raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode()
    with report.open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main()