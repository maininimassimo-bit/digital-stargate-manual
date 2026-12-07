"""Replay the actual JavaScript readback request chunks over the Windows frame transport."""
from concurrent.futures import ThreadPoolExecutor
import json
from multiprocessing import Pipe
from pathlib import Path
import sys
import tempfile
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from risultati import serve_results
from trasporto_testimone import Client, need


def main(root, lab, captured):
    frozen=json.loads(captured.read_bytes())
    scope,cases=frozen["scope"],frozen["cases"]
    manifest=json.loads((root/"BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207"/"manifest.json").read_bytes())
    token=uuid4().hex+uuid4().hex
    with tempfile.TemporaryDirectory(dir=lab,prefix="results-") as work, ThreadPoolExecutor(max_workers=1) as pool:
        scratch=Path(work)
        def start():
            host,peer=Pipe()
            def serve():
                with host:
                    return serve_results(host,root,scratch,scope,token,lambda current:current==scope)
            return Client(peer,scope,token),pool.submit(serve)
        def visit(client,steps):
            detail=steps[0]["detail"]
            field,ref=detail["field"],detail["visit"]
            exposure=manifest[field]["exposures"][ref]
            hold=client.call("hold",dict(field=field,visit=ref,pins={
                "science":exposure["sciimg"]["fitsSha256"],"mask":exposure["mskimg"]["fitsSha256"]}))
            need(hold["status"]=="held","TEST_HOLD")
            control=dict(field=field,visit=ref,exchange=hold["exchange"])
            for _ in range(2):
                need(client.call("validate",control)["status"]=="valid","TEST_VALIDATE")
            need(client.call("release",control)["status"]=="released","TEST_RELEASE")
            need(not any(scratch.iterdir()),"TEST_CUSTODY_RESIDUE")
        client,future=start()
        with client.stream:
            for steps in cases:
                visit(client,steps)
                for step in steps:
                    ack=client.call(step["action"],step["detail"])
                need(ack["status"]=="accepted","TEST_RESULT_NOT_ACCEPTED")
            need(client.call("finish",{})=={"status":"finished","visits":14},"TEST_INCOMPLETE_RUN")
            outputs=future.result(timeout=12)
        need(len(outputs)==14 and sum(len(entry["records"]) for entry in outputs)==616,"TEST_TOTAL")
        for kind, reason in (("hash","PHOTO_RESULT_HASH"),("offset","PHOTO_RESULT_CHUNK"),
                             ("missing","PHOTO_RESULTS_INCOMPLETE")):
            client,future=start()
            with client.stream:
                steps=cases[0]
                visit(client,steps)
                if kind=="missing":
                    client.send("finish",{})
                elif kind=="offset":
                    client.call(steps[0]["action"],steps[0]["detail"])
                    client.send(steps[1]["action"],{**steps[1]["detail"],"offset":1})
                else:
                    for idx, step in enumerate(steps[:-1]):
                        data=step["detail"]
                        if idx==1:
                            data={**data,"text":"!"+data["text"][1:]}
                        client.call(step["action"],data)
                    client.send(steps[-1]["action"],steps[-1]["detail"])
                try:
                    future.result(timeout=12)
                except ValueError as error:
                    need(str(error)==reason,"TEST_WRONG_REJECTION:"+str(error))
                else:
                    raise ValueError("TEST_UNEXPECTED_ACCEPTANCE")
                need(not any(scratch.iterdir()),"TEST_FAILURE_RESIDUE")
    return dict(visits=len(outputs),stars=sum(len(entry["records"]) for entry in outputs),
                capturedDigests=[x["receipt"]["resultSha256"] for x in outputs],
                maxChunks=max(len(steps)-2 for steps in cases),casesRejected=3,
                nativeRuntimeUsed=False,canonicalAdmissionRequested=False)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    with Path(sys.argv[4]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(report["visits"],report["stars"],report["maxChunks"])
