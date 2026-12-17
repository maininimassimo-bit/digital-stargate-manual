"""Apply the independent review finding to the v4 broker observation helper."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError("Frozen review boundary differs")
    return source.replace(old,new)


def main(prior,target):
    plan=json.loads(pinned(prior/"protocollo.json","da19cff709735cab93d665d1c927deeef9705cdb8b12745c2103166b35df9e92"))
    plan["method"]+=" A broken progress output stream must not interrupt custody or prevent observing terminal broker state."
    raw=(json.dumps(plan,sort_keys=True,indent=2)+"\n").encode()
    (target/"protocollo.json").write_bytes(raw)
    for name,pin in (("attesta.py",plan["attestation"]),("broker.py",plan["pins"]["broker"])):
        (target/name).write_bytes(pinned(prior/name,pin))
    data=pinned(prior/"diagnostica.py","c5b3d17940eb1e78fee56b1cdefe8e748ddf88de2069ca87d101427ca1e34c46").decode()
    data=once(data,"da19cff709735cab93d665d1c927deeef9705cdb8b12745c2103166b35df9e92",sha256(raw).hexdigest())
    data=once(data,"    wait_errors, status_errors, inconsistent = {}, {}, 0",
              "    wait_errors, status_errors, inconsistent = {}, {}, 0\n    notice_error = None")
    data=once(data,"statusErrors=status_errors, inconsistentSignaled=inconsistent)",
              "statusErrors=status_errors, inconsistentSignaled=inconsistent, noticeError=notice_error)")
    old="""        if cycles == 1 or cycles % 12 == 0:
            notice(dict(stage="brokerTerminalStatePending", waits=cycles, timeouts=timeouts,
                        waitErrors=wait_errors.copy(), statusErrors=status_errors.copy(),
                        inconsistentSignaled=inconsistent, custodyRetained=True))"""
    new="""        if notice_error is None and (cycles == 1 or cycles % 12 == 0):
            try:
                notice(dict(stage="brokerTerminalStatePending", waits=cycles, timeouts=timeouts,
                            waitErrors=wait_errors.copy(), statusErrors=status_errors.copy(),
                            inconsistentSignaled=inconsistent, custodyRetained=True))
            except OSError as error:
                notice_error = dict(type=type(error).__name__, errno=error.errno,
                                    winerror=getattr(error, "winerror", None))"""
    data=once(data,old,new)
    (target/"diagnostica.py").write_text(data,encoding="utf-8",newline="\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
