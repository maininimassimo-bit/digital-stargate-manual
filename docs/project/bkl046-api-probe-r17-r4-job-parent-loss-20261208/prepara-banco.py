from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
raw = (root / "banco-custode-job.py").read_bytes()
assert sha256(raw).hexdigest() == "38988de24b5ed68a0a75b777231f207ca256b2d23659563b05a13b4e6d4cae84"
source = raw.decode("utf-8-sig").replace("\r\n","\n")
prefix = source.split("def exercise(api, folder, scenario):",1)[0]
prefix = prefix.replace("source, digest, scratch, operation = args[:-2]",
                        "source, digest, scratch, operation, scenario = args[:-2]")
old = """job = job_api["new_job"]()
transfer = scope["transfer_launch_custody"]"""
new = """import threading,time
job = job_api["new_job"]()
job_lock = threading.Lock()
closed = False

def close_job_once():
    global closed
    with job_lock:
        if not closed:
            assert job_api["close"](job)
            closed=True

transfer = scope["transfer_launch_custody"]
original_class = scope["OriginalProcess"]

class ObservedParent(original_class):
    def __init__(self,*arguments):
        super().__init__(*arguments)
        expected=(self.identity["pid"],str(self.identity["creationFiletime"]))
        original_handle=self.handle

        def watch():
            assert api.process_identity(original_handle)==expected
            assert api.wait(original_handle,20000)==0
            assert api.process_identity(original_handle)==expected
            emit({"parentExitObserved":True})
            if scenario=="delay_close":
                limit=time.monotonic()+8
                barrier=state.parent/"allow_job_close"
                while not barrier.exists() and time.monotonic()<limit:
                    time.sleep(0.01)
                assert barrier.exists()
            close_job_once()
            emit({"jobClosed":True})

        self.watcher=threading.Thread(target=watch,daemon=True)
        self.watcher.start()

    def close(self):
        watcher=getattr(self,"watcher",None)
        if watcher is not None:
            watcher.join(timeout=3)
            assert not watcher.is_alive()
        super().close()

scope["OriginalProcess"]=ObservedParent"""
assert prefix.count(old)==1
prefix=prefix.replace(old,new)
old='finally:\n    assert job_api["close"](job)\n'
assert prefix.count(old)==1
prefix=prefix.replace(old,'finally:\n    close_job_once()\n')
out=prefix+(root/"estensione.py.txt").read_text(encoding="utf-8-sig")
(root/"collauda.py").write_bytes(out.encode("utf-8"))
