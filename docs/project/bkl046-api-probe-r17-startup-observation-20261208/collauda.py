import csv
import io
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parent
MODULE=runpy.run_path(str(ROOT/"analizza-procmon.py"))
classify=MODULE["classify_trace"]
SCOPE=dict(pid=1200,parentPid=100,image="testimone.exe",work=r"O:\lab\work")


def row(p, name, operation, path="", detail="", result="SUCCESS"):
    return ["09:35:01.0000000",name,str(p),operation,path,result,detail]


def encode(rows):
    out=io.StringIO(newline="")
    writer=csv.writer(out)
    writer.writerow(MODULE["HEADER"])
    writer.writerows(rows)
    return out.getvalue().encode()


def refuse(raw, reason, scope=SCOPE):
    try:
        classify(raw,scope)
    except ValueError as error:
        assert str(error)==reason,(reason,str(error))
        return reason
    raise AssertionError("Unexpected approval")


def main(report, historical):
    start=row(1200,"testimone.exe","Process Start",detail="Parent PID: 100, Command line: witness")
    end=row(1200,"testimone.exe","Process Exit",detail="Exit Status: 0")
    child_start=row(1201,"figlio.exe","Process Start",detail="Parent PID: 1200, Command line: child")
    child_exit=row(1201,"figlio.exe","Process Exit")
    nested=[
        start,
        row(1200,"testimone.exe","CreateFile",r"O:\lab\work\inside.bin","Desired Access: Generic Write, Disposition: Create"),
        child_start,
        row(1201,"figlio.exe","WriteFile",r"O:\lab\elsewhere\outside.bin"),
        row(1201,"figlio.exe","TCP Connect","127.0.0.1:31000 -> 127.0.0.1:31001"),
        child_exit, end]
    result=classify(encode(nested),SCOPE)
    events=result["events"]
    assert [r["pid"] for r in result["processes"]]==[1200,1201]
    assert [x["kind"] for x in events]==["FILE_POSSIBLE_MUTATION","FILE_MUTATION","NETWORK"]
    assert [x["underWorkLexical"] for x in events]==[True,False,None]
    cases=dict(positive={"processCount":2,"fileCandidates":2,"outsideWork":1,"networkEvents":1},
               reused=refuse(encode(nested+[start,end]),"REUSED_TREE_PID"),
               dropout=refuse(encode(nested[:-2]+[end]),"PROCESS_EXIT_NOT_CAPTURED"),
               wrong_parent=refuse(encode(nested),"ROOT_IDENTITY",dict(SCOPE,parentPid=101)),
               missing_start=refuse(encode(nested[1:]),"ROOT_START_NOT_CAPTURED_BEFORE_EVENTS"))
    historical_checked=None
    if historical:
        # Keep the older export local. Check structure and absence of an exact
        # witness start without including any path from that export in output.
        raw=historical.read_bytes()
        historical_checked=refuse(raw,"ROOT_START_NOT_CAPTURED",dict(SCOPE,pid=4294967294))
    values=dict(schema="BKL046_STARTUP_PROCMON_PARSER_FIXTURE_V1",cases=cases,
                historicalCaptureChecked=historical_checked,collectionQualified=False,
                realWitnessCaptureExecuted=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(values,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(values,sort_keys=True))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
