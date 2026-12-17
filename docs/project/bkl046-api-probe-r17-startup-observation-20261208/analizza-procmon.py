"""Summarize Procmon CSV only for a complete, explicitly bound process tree."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path, PureWindowsPath
import re
import sys

HEADER = ["Time of Day","Process Name","PID","Operation","Path","Result","Detail"]
FILE_MUTATIONS = {"WriteFile","SetEndOfFileInformationFile","SetAllocationInformationFile",
                  "SetDispositionInformationFile","SetDispositionInformationEx",
                  "SetRenameInformationFile","SetRenameInformationEx",
                  "SetBasicInformationFile","SetSecurityFile","SetLinkInformationFile"}
REG_MUTATIONS = {"RegCreateKey","RegSetValue","RegDeleteKey","RegDeleteValue","RegRenameKey","RegSetKeySecurity"}
PARENT = re.compile(r"(?:^|,\s*)Parent PID:\s*([0-9]+)(?=,|$)",re.IGNORECASE)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pid(row):
    require(re.fullmatch(r"[1-9][0-9]{0,9}",row["PID"]) is not None, "CSV_PID")
    return int(row["PID"])


def scoped(path, root):
    name = PureWindowsPath(path)
    return (name.is_absolute() and ".." not in name.parts and
            not any(x.endswith((" ", ".")) for x in name.parts[1:]) and name.is_relative_to(root))


def classify_trace(raw, spec):
    require(len(raw)<=32*1024*1024,"CSV_LIMIT")
    require(type(spec["pid"]) is int and spec["pid"]>0 and PureWindowsPath(spec["work"]).is_absolute(),
            "SCOPE")
    encoding = "utf-16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"
    records = csv.DictReader(io.StringIO(raw.decode(encoding),newline=""))
    require(records.fieldnames == HEADER,"CSV_COLUMNS")
    root = PureWindowsPath(spec["work"])
    seen = {}
    open_pids = set()
    tree = set()
    process_rows = {}
    notes = []
    count = 0

    def add(p, row, kind):
        if len(notes) >= 3000:
            raise ValueError("CSV_OBSERVATION_LIMIT")
        path = row["Path"]
        notes.append(dict(pid=p, kind=kind, operation=row["Operation"], result=row["Result"],
                          path=path, underWorkLexical=scoped(path,root) if kind.startswith("FILE") else None))

    for row in records:
        count += 1
        require(count<=300000 and None not in row and all(type(value) is str for value in row.values()), "CSV_ROWS")
        operation = row["Operation"]
        p = pid(row)
        if operation=="Process Start":
            seen[p] = seen.get(p,0)+1
            require(p not in tree,"REUSED_TREE_PID")
            relation=PARENT.search(row["Detail"])
            is_root=(p==spec["pid"])
            if is_root or (relation and int(relation[1]) in open_pids):
                require(seen[p]==1 and relation and row["Result"]=="SUCCESS","AMBIGUOUS_PROCESS_START")
                parent=int(relation[1])
                require(not is_root or (row["Process Name"].casefold()==spec["image"].casefold() and
                       parent==spec["parentPid"]),"ROOT_IDENTITY")
                tree.add(p)
                open_pids.add(p)
                process_rows[p]=dict(pid=p,parentPid=parent,image=row["Process Name"],
                                     startRow=count,exitRow=None)
        elif p in tree:
            require(p in open_pids,"EVENT_AFTER_PROCESS_EXIT")
            need_image=process_rows[p]["image"].casefold()
            require(row["Process Name"].casefold()==need_image,"TREE_IMAGE_CHANGED")
            if operation=="Process Exit":
                require(row["Result"]=="SUCCESS","PROCESS_EXIT_STATUS")
                process_rows[p]["exitRow"]=count
                open_pids.remove(p)
            elif operation in FILE_MUTATIONS:
                add(p,row,"FILE_MUTATION")
            elif operation=="CreateFile":
                detail=row["Detail"]
                if re.search(r"(?i)(Generic Write|Write Data|Append Data|Delete|Overwrite|Supersede|Disposition: Create)",detail):
                    add(p,row,"FILE_POSSIBLE_MUTATION")
                elif not detail:
                    add(p,row,"FILE_NEEDS_REVIEW")
            elif operation=="CreateFileMapping":
                add(p,row,"FILE_MAPPING")
            elif operation.startswith(("TCP ","UDP ")):
                add(p,row,"NETWORK")
            elif operation in REG_MUTATIONS:
                add(p,row,"REGISTRY_MUTATION")
            elif operation.startswith(("Set","DeviceIoControl","FileSystemControl")):
                add(p,row,"OTHER_NEEDS_REVIEW")
        elif p==spec["pid"] and operation!="Process Create":
            raise ValueError("ROOT_START_NOT_CAPTURED_BEFORE_EVENTS")
    require(spec["pid"] in tree,"ROOT_START_NOT_CAPTURED")
    require(not open_pids,"PROCESS_EXIT_NOT_CAPTURED")
    return dict(schema="BKL046_STARTUP_PROCMON_REPLAY_V1",traceSha256=sha256(raw).hexdigest(),
                capturedRows=count,processes=list(process_rows.values()),events=notes,
                coverage="CSV process lifecycle plus explicit event categories; lexical paths only",
                captureCompletenessAttested=False,nativeAdmissionRequested=False,pixInsightStarted=False)


def main(csv_path, spec_path, output):
    spec=json.loads(spec_path.read_bytes())
    data=classify_trace(csv_path.read_bytes(),spec)
    with output.open("x",encoding="utf-8") as file:
        json.dump(data,file,sort_keys=True,indent=2)
        file.write("\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
