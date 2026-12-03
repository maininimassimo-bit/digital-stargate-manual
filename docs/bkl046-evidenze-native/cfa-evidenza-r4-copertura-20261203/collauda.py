import json
from pathlib import Path
import sys
import tempfile


def main():
    directory = Path(__file__).resolve().parent
    sys.path.insert(0,str(directory))
    import raccogli as cfa

    adapter = Path(sys.argv[1]).resolve(strict=True)
    r4 = cfa.legacy(adapter)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp).resolve()
        source = b"fixture script"
        stage_bytes = b"fixture stage"
        source_pin, stage_pin = cfa.sha(source), cfa.sha(stage_bytes)
        (stage/"entry.js").write_bytes(source)
        (stage/"stage-manifest.json").write_bytes(stage_bytes)
        intent = dict(schema="BKL046_CFA_COVERAGE_REVIEW_CANDIDATE_V1",
                      comparatorSha256=cfa.COMP,pjsrSha256=cfa.PJSR,
                      entrySha256=source_pin,stageManifestSha256=stage_pin)
        (stage/"launch-intent.json").write_text(json.dumps(intent))
        cases = []
        for pattern in cfa.PATTERNS:
            for arm in cfa.ARMS:
                root = stage/"products"/pattern/arm
                root.mkdir(parents=True)
                files = [root/name for name in ("rgb.fits","weights.fits")]
                for file in files:
                    file.write_bytes(("fixture "+pattern+arm+file.name).encode())
                cases.append(dict(pattern=pattern,arm=arm,paths=[f.as_posix() for f in files],
                                  weightMeaning="UNCLASSIFIED_NATIVE_WEIGHT_WINDOW"))
        receipt = stage/"products"/"receipt.json"
        receipt.write_text(json.dumps(dict(stageSha256=stage_pin,build=1719,complete=True,cases=cases)))
        started = "2026-12-03T08:00:00+00:00"
        launch = "2026-12-03T08:00:02+00:00"
        observed = "2026-12-03T08:00:05+00:00"
        ticks = r4["filetime"]
        own = dict(pid=101,callerPid=102,creationFiletime=ticks(started)+10000000)
        active = dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=cfa.OPERATION,
                      reservation="4cbe2b9a-6ccf-4ce2-81bf-5ab564c1fbf8",coordinatorPid=103,startedUTC=started)
        active_raw, own_raw = map(r4["canonical"],(active,own))
        records = dict(active=active_raw,acquired=active_raw,original=own_raw)
        frame = dict(operation=cfa.OPERATION,reservation=active["reservation"],manifestSha256=r4["R4_MANIFEST"],
                     pid=101,callerPid=102,creationFiletime=str(own["creationFiletime"]),
                     activeSha256=cfa.sha(active_raw),originalSha256=cfa.sha(own_raw))
        running = dict(schema=r4["HANDLE_SCHEMA"],state="ORIGINAL_HANDLE_RUNNING",pid=104,
                       creationFiletime=str(ticks(launch)+10000000), imageSha256=r4["PIXINSIGHT_SHA"],
                       sameOriginalPopenAndHandle=True,nativeProfileIdentityObserved=True,
                       originalHandleClosedByCollector=False,processSignalsSent=0,freshPidQueriesAfterPin=0,
                       originalHandleExitCode=259,popenExitAfter=None,originalHandleExitFiletime="0")
        init = dict(identity_adapter=adapter,stage=stage,stage_pin=stage_pin,source_pin=source_pin,
                    records=records,frame=frame,native=running,launch=launch,observed=observed)
        binding,pin = cfa.before_exit(**init)
        ended = dict(running,state="ORIGINAL_HANDLE_EXIT_OBSERVED",originalHandleExitCode=0,
                     popenExitAfter=0,originalHandleExitFiletime=str(ticks(observed)+10000000))
        args = dict(identity_adapter=adapter,stage=stage,binding=binding,binding_pin=pin,
                    records=records,native_exit=ended)
        result = cfa.after_exit(**args)
        assert not result["commonReleaseAuthorized"] and len(result["outputHashes"])==40
        rejected = 0

        def reject(call, label):
            nonlocal rejected
            try:
                call()
            except ValueError as error:
                assert str(error)==label, str(error)
                rejected += 1
            else:
                raise AssertionError("Unexpected acceptance")

        reject(lambda:cfa.before_exit(**dict(init,frame=dict(frame,creationFiletime="1"))),"R4_FRAME_DIFFERS")
        reject(lambda:cfa.after_exit(**dict(args,native_exit=dict(ended,pid=105))),"NATIVE_HANDLE_CHANGED")
        reject(lambda:cfa.after_exit(**dict(args,native_exit=dict(ended,originalHandleExitCode=1))),"NATIVE_EXIT_UNCONFIRMED")
        reject(lambda:cfa.after_exit(**dict(args,records=dict(records,original=own_raw+b" "))),"R4_RECORDS_CHANGED")
        original_receipt = receipt.read_bytes()
        receipt.write_bytes(original_receipt+b" ")
        reject(lambda:cfa.after_exit(**args),"NATIVE_PRODUCTS_CHANGED")
        receipt.write_bytes(original_receipt)
        target = stage/"products"/"RGGB"/"distinct"/"weights.fits"
        target.write_bytes(b"changed")
        reject(lambda:cfa.after_exit(**args),"NATIVE_PRODUCTS_CHANGED")
    print(json.dumps(dict(positive=2,negative=rejected,exportHashes=40,simulated=True,nativeExecutions=0)))


if __name__=="__main__":
    main()
