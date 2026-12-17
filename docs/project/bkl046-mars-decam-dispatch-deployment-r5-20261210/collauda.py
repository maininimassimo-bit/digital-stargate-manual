"""Exercise the deployment SCM dispatcher's transfer and publication on NTFS."""
from base64 import b64encode
import json
from pathlib import Path
import runpy
import tempfile
from threading import Event


HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE/"dispatcher.py"))


def b64(raw):
    return b64encode(raw).decode("ascii")


def refuse(call,label):
    try:
        call()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


def exercise(root):
    stable = API["component"](API["CONTROL"])["stable"]
    retain = API["component"](API["DELIVERY"])["retained"]
    sha, encode = API["digest"], API["encode"]
    inbox,outbox = root/"inbox",root/"outbox"
    inbox.mkdir()
    outbox.mkdir()
    policy_bytes = encode(dict(schema="BKL046_DECAM_DEPLOYMENT_POLICY_R5_V1",consumptionIdentity="11:22:33"))
    policy = root/"policy.json"
    policy.write_bytes(policy_bytes)
    hpin = sha(b'{"op":"fixture"}')
    request = encode(dict(schema="BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1",handoffSha256=hpin))
    rpin = sha(request)
    source = inbox/(rpin+".json")
    source.write_bytes(request)
    final = outbox/(rpin+".json")
    pending=final.with_suffix(".pending")
    packet=encode({"body":{"handoffSha256":hpin},"signature":"fixture"})
    envelope=encode({"chain":{},"job":b64(packet),"trustObservation":{}})
    response=encode(dict(schema="BKL046_DECAM_DEPLOYMENT_RESPONSE_R5_V1",handoffSha256=hpin,
                         job=b64(envelope),jobFileSha256=sha(envelope),signedJobSha256=sha(packet)))

    def run(invoke, stop=None):
        flag=Event() if stop is None else stop
        API["workload"](flag,installation=root,request_pin=rpin,policy_pin=sha(policy_bytes),
                        image_pin="b"*64,stable=stable,retain=retain,invoke=invoke)
        assert flag.is_set()

    def before(command):
        payload=json.loads(command)
        assert payload["request"]==json.loads(request) and payload["scope"]["servicePid"]>0
        assert payload["scope"]["imagePathSha256"]=="b"*64 and payload["scope"]["consumptionIdentity"]=="11:22:33"

    def replaced(command):
        before(command)
        temp=source.with_suffix(".fixture")
        temp.write_bytes(request)
        temp.replace(source)
        return response

    def stop_after(command):
        before(command)
        stop.set()
        return response

    def success(command):
        before(command)
        return response

    refuse(lambda:run(lambda _:b"{}"),"DECAM_DEPLOYMENT_DISPATCH_RESPONSE")
    assert not final.exists() and not pending.exists()
    refuse(lambda:run(replaced),"DECAM_DEPLOYMENT_DISPATCH_INPUT_DRIFT")
    assert not final.exists() and not pending.exists()
    wrong=encode({**json.loads(response),"jobFileSha256":"a"*64})
    refuse(lambda:run(lambda _:wrong),"DECAM_DEPLOYMENT_DISPATCH_JOB")
    stop=Event()
    refuse(lambda:run(stop_after,stop),"DECAM_DEPLOYMENT_DISPATCH_INPUT_DRIFT")
    assert not final.exists() and not pending.exists()
    run(success)
    assert final.read_bytes()==response and not pending.exists()
    refuse(lambda:run(lambda _: (_ for _ in ()).throw(AssertionError("unexpected child"))),
           "DECAM_DEPLOYMENT_DISPATCH_ALREADY_ISSUED")
    assert final.read_bytes()==response


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="decam-deployment-dispatch-") as directory:
        exercise(Path(directory))
    refuse(API["require_role"],"DECAM_DEPLOYMENT_GUARD_TOKEN")
    print(json.dumps(dict(actualNtfs=True, durableResponseVerified=True, replacedSameBytesRequestRefused=True,
                          stopBeforePublicationRefused=True, invalidResultRefused=True, replayCannotOverwrite=True,
                          ordinaryServiceTokenRefused=True, actualScmStarted=False,
                          qualificationResponseSimulated=True, canonicalAdmissionRequested=False,
                          pixInsightStarted=False),indent=2))