from hashlib import sha256
from pathlib import Path

root=Path(__file__).resolve().parent
raw=(root/"banco-custode-job.py").read_bytes()
assert sha256(raw).hexdigest()=="38988de24b5ed68a0a75b777231f207ca256b2d23659563b05a13b4e6d4cae84"
source=raw.decode("utf-8-sig").replace("\r\n","\n").split("def exercise(api, folder, scenario):",1)[0]


def change(before,after):
    global source
    assert source.count(before)==1,before
    source=source.replace(before,after)


change("source, digest, scratch, operation = args[:-2]",
       "source, digest, scratch, operation, milliseconds = args[:-2]")
change("""job = job_api["new_job"]()
transfer = scope["transfer_launch_custody"]""", """import threading,time
job = job_api["new_job"]()
transfer = scope["transfer_launch_custody"]
lease_class = scope["Lease"]
stop = threading.Event()
gate = threading.Lock()
expired = False
closed = False
deadline = None
monitor = None

def close_job():
    global closed
    if not closed:
        assert job_api["close"](job)
        closed=True

def watch_execution():
    global expired
    while True:
        left=deadline-time.perf_counter_ns()
        if left<=0:
            with gate:
                if stop.is_set():return
                expired=True
                close_job()
                emit(dict(deadlineExpired=True,jobClosed=True,delayNs=time.perf_counter_ns()-deadline))
                return
        if stop.wait(left/1e9):return

class GuardedLease(lease_class):
    def release_after_exit(self, code):
        with gate:
            if expired or (deadline is not None and time.perf_counter_ns()>=deadline):
                raise RuntimeError("R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION")
            super().release_after_exit(code)
            stop.set()

scope["Lease"]=GuardedLease""")
change("""def transfer_with_temporary_job(lease, original):
    packet = transfer(lease,original)""", """def transfer_with_temporary_job(lease, original):
    global deadline,monitor
    packet = transfer(lease,original)""")
change("""    return dict(originalHandoff=packet,temporaryJobHandle=str(handle))""", """    assert deadline is None
    deadline=time.perf_counter_ns()+int(milliseconds)*1000000
    monitor=threading.Thread(target=watch_execution,daemon=True)
    monitor.start()
    return dict(originalHandoff=packet,temporaryJobHandle=str(handle),deadlineNs=deadline)""")
change("""finally:
    assert job_api["close"](job)
'''""", """except RuntimeError as err:
    emit(dict(held=str(err)))
    raise SystemExit(51)
finally:
    stop.set()
    if monitor is not None:
        monitor.join(timeout=3)
        assert not monitor.is_alive()
    with gate:close_job()
'''""")
change("""folder = Path(args[0])
pid, birth = api.process_identity(api.current())""", """import time
folder = Path(args[0])
pid, birth = api.process_identity(api.current())""")
change("""    custody.require_live()
    assert job_api["resume"](info.thread)==1""", """    custody.require_live()
    if time.perf_counter_ns()>=packet["deadlineNs"]:
        raise RuntimeError("R4_JOB_LOCAL_DEADLINE_REACHED")
    assert job_api["resume"](info.thread)==1""")
change("""          eligible=guardian_live and resumed and code==0))""",
       """          eligible=guardian_live and resumed and code==0 and time.perf_counter_ns()<packet["deadlineNs"]))""")
out=source+(root/"estensione.py.txt").read_text(encoding="utf-8-sig")
(root/"collauda.py").write_bytes(out.encode())
