"""Verify the known startup witness against a Tracerpt CSV exported from its ETL."""
from collections import defaultdict
import csv
import ctypes
from datetime import datetime, timedelta, timezone
from hashlib import file_digest
import json
from pathlib import Path, PureWindowsPath
import re
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def number(value):
    return int(value, 16 if value.lower().startswith("0x") else 10)


def device_for(drive):
    function=ctypes.WinDLL("kernel32",use_last_error=True).QueryDosDeviceW
    function.argtypes=(ctypes.c_wchar_p,ctypes.c_wchar_p,ctypes.c_uint32)
    function.restype=ctypes.c_uint32
    result=ctypes.create_unicode_buffer(32768)
    if not function(drive,result,len(result)):
        raise ctypes.WinError(ctypes.get_last_error())
    return result.value


def timepoint(ticks):
    start=datetime(1601,1,1,tzinfo=timezone.utc)
    return (start+timedelta(microseconds=ticks//10)).isoformat()


def parse_capture(folder):
    receipt=json.loads((folder/"testimone.json").read_bytes())
    transfer=json.loads((folder/"consegna.json").read_bytes())
    trace=folder/"testimone.etl"
    trace_hash=digest(trace)
    require(transfer["traceSha256"].lower()==trace_hash and transfer["captureStarted"] and
            not transfer["nativeRun"] and not receipt["nativeAdmissionRequested"] and
            not receipt["pixInsightStarted"],"Trace binding or native side effects")
    wpr=json.loads((folder/"sessione-wpr.json").read_bytes())
    require(len(wpr)==3 and all(record["Exit"]==0 for record in wpr),"WPR workflow incomplete")
    live_drops=[int(count) for count in re.findall(r"(?im)^\s*(?:Dropped event|Events Lost)\s*:\s*(\d+)\s*$",
                                                   wpr[1]["Text"])]
    require(len(live_drops)==3 and not any(live_drops),"WPR collector loss")
    analysis=folder/"analisi-locale"
    summary=(analysis/"riepilogo.txt").read_bytes()
    enc="utf-16" if summary.startswith((b"\xff\xfe",b"\xfe\xff")) else "cp1252"
    summary=summary.decode(enc,errors="replace")
    found=re.search(r"(?im)^Total Events\s+Processed\s+(\d+)\s*$",summary)
    lost=re.search(r"(?im)^Total Events\s+Lost\s+(\d+)\s*$",summary)
    require(found is not None and lost is not None and int(lost[1])==0,"Tracerpt loss")
    expected_rows=int(found[1])

    witness,child=receipt["pid"],receipt["childPid"]
    parents={witness:receipt["parentPid"],child:witness}
    work=PureWindowsPath(receipt["work"])
    device=device_for(work.drive)
    targets={witness:(device+str(work/"own-touch.bin")[2:],15,"inside"),
            child:(device+str(work.parent/"outside-work.bin")[2:],19,"outside")}
    csv_path=analysis/"eventi.csv"
    csv_hash=digest(csv_path)
    row_count=0
    process=defaultdict(list)
    file_events=defaultdict(list)
    registry=[]
    network=[]
    with (analysis/"eventi.csv").open("rt",encoding="utf-16",newline="") as stream:
        records=csv.reader(stream,skipinitialspace=True)
        headers=next(records)
        require(len(headers)==20 and headers[9:11]==["PID","TID"] and
                headers[16]=="Clock-Time" and headers[-1]=="User Data","Tracerpt CSV schema")
        for row in records:
            require(len(row)>=19,"Incomplete tracerpt CSV row")
            row_count+=1
            provider,operation=row[0].strip(),row[1].strip()
            tick=number(row[16])
            pid=number(row[9])
            payload=row[19:]
            if provider=="Process" and operation in {"Start","End"} and len(payload)>=8:
                target_pid=number(payload[1])
                if target_pid in parents:
                    process[target_pid].append((operation,tick,payload))
            if pid in targets and provider=="FileIo" and operation in {"Create","Write","OperationEnd"}:
                file_events[pid].append((tick,number(row[10]),operation,payload))
            if pid==child and provider=="Registry" and operation in {"Open","QueryValue"}:
                registry.append((tick,number(row[10]),operation,payload))
            if pid in targets and provider=="Microsoft-Windows-TCPIP" and row[2] in {"1017","1033"}:
                network.append((tick,row[2],pid,payload))
    require(row_count==expected_rows,("CSV count",row_count,expected_rows))
    require(csv_hash==digest(csv_path),"CSV changed during analysis")

    lifetimes={}
    for pid,ppid in parents.items():
        events=process[pid]
        require(len(events)==2 and [item[0] for item in events]==["Start","End"],("PID lifetime multiplicity",pid))
        (_,start,before),(_,end,after)=events
        require(start<end and before[0]==after[0] and
                all(number(p[2])==ppid and receipt["image"] in p[7:] for p in (before,after)) and
                number(after[4])==0,("PID identity or exit",pid))
        lifetimes[pid]=(start,end)
    first,last=lifetimes[witness]
    child_first,child_last=lifetimes[child]
    require(first<child_first<child_last<last,"Parent and child lifetimes do not nest")

    writes={}
    for pid,(path,size,kind) in targets.items():
        lower,upper=lifetimes[pid]
        events=file_events[pid]
        completions=[]
        for index,(tick,tid,action,data) in enumerate(events):
            if (action!="Create" or len(data)!=7 or data[-1].casefold()!=path.casefold()):
                continue
            obj=data[1]
            for j in range(index+1,len(events)):
                t,thread,op,p=events[j]
                if op=="Create" and len(p)>1 and p[1]==obj:
                    break
                if op!="Write" or thread!=tid or len(p)!=8 or p[2]!=obj or number(p[5])!=size:
                    continue
                irp=p[1]
                following=next(((c,p) for c,thread,op,p in events[j+1:] if
                    thread==tid and op=="OperationEnd" and len(p)==3 and p[0]==irp),None)
                if following and number(following[1][2])==0 and lower<=tick<t<following[0]<=upper:
                    completions.append((tick,t,following[0]))
        require(len(completions)==1,("Expected one correlated successful write",kind,completions))
        a,b,c=completions[0]
        writes[kind]=dict(pid=pid,bytes=size,leaf=PureWindowsPath(path).name,createUtc=timepoint(a),
                          writeUtc=timepoint(b),completionUtc=timepoint(c))

    expected_key=receipt["registryKeyRead"].removeprefix("HKLM\\").casefold()
    read_value=[]
    for opened,tid,op,p in registry:
        if op!="Open" or len(p)!=5 or number(p[1])!=0 or p[-1].casefold()!=expected_key:
            continue
        for queried,match_tid,action,q in registry:
            if (action=="QueryValue" and match_tid==tid and len(q)==5 and number(q[1])==0
                    and q[-1]=="ProductName" and child_first<=opened<queried<=child_last
                    and 0<queried-opened<=2500000):
                read_value.append((opened,queried,p[3]==q[3]))
    require(len(read_value)==1,("Witness registry evidence",read_value))
    opened,queried,same_handle=read_value[0]

    listen=f'127.0.0.1:{receipt["loopbackPort"]}'
    clients=[(tick,p) for tick,event,pid,p in network if event=="1033" and pid==child and len(p)>=6 and
             p[3]==listen and p[1].startswith("127.0.0.1:") and p[4]=="STATUS_SUCCESS" and number(p[5])==child]
    require(len(clients)==1,"Witness loopback connect")
    connected,p=clients[0]
    accepted=[tick for tick,event,pid,q in network if event=="1017" and len(q)>=6 and
              q[1]==listen and q[3]==p[1] and q[4]=="STATUS_SUCCESS" and number(q[5])==witness
              and child_first<=tick<=child_last]
    require(len(accepted)==1 and child_first<=connected<=child_last,"Witness loopback accept")

    return dict(schema="BKL046_R18_WPR_STARTUP_WITNESS_ANALYSIS_V1",traceSha256=trace_hash,
                traceBytes=trace.stat().st_size,tracerptEvents=row_count,reportedEventsLost=0,
                liveCollectorLossCounters=live_drops,volumenameResolvedDuringAnalysis=device,
                lifetimes={str(pid):dict(parentPid=parents[pid],startUtc=timepoint(span[0]),endUtc=timepoint(span[1]),
                                        sameKernelIdentity=True,exitCode=0) for pid,span in lifetimes.items()},
                writes=writes,registry=dict(pid=child,key=receipt["registryKeyRead"],valueName="ProductName",
                                           openUtc=timepoint(opened),queryUtc=timepoint(queried),
                                           linkedBySameThreadAndTime=True,sameReportedKeyHandle=same_handle),
                loopback=dict(clientPid=child,serverPid=witness,port=receipt["loopbackPort"],
                              connectUtc=timepoint(connected),acceptUtc=timepoint(accepted[0])),
                inputSha256=dict(csv=csv_hash,summary=digest(analysis/"riepilogo.txt"),
                                 witnessReceipt=digest(folder/"testimone.json"),
                                 captureReceipt=digest(folder/"consegna.json"),wprStatus=digest(folder/"sessione-wpr.json")),
                nativeAdmissionRequested=False,pixInsightStarted=False,witnessOnly=True)


if __name__=="__main__":
    result=parse_capture(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")

