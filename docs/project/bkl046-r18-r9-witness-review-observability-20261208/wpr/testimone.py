"""Create known process, file and local TCP events for a startup collector pilot."""
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import winreg


def child(folder,port):
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as handle:
        product, _ = winreg.QueryValueEx(handle,"ProductName")
        if not isinstance(product,str) or not product:
            raise RuntimeError("Missing benign registry read witness")
    data=b"DSG startup witness"
    with (folder/"outside-work.bin").open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    with socket.create_connection(("127.0.0.1",port),timeout=4) as connection:
        connection.sendall(data)
        if connection.recv(1)!=b"+":
            raise RuntimeError("Unexpected loopback acknowledgement")


def main(mount,receipt):
    mount=mount.resolve(strict=True)
    if os.environ.get("COMPUTERNAME","").upper()!="DSG-SHARED" or mount.drive!="O:" or receipt.exists():
        raise ValueError("Expected DSG-Shared, isolated O: target and a new receipt")
    with tempfile.TemporaryDirectory(prefix="DSG-startup-capture-",dir=mount) as tmp:
        folder=Path(tmp)
        work=folder/"work"
        work.mkdir()
        (work/"own-touch.bin").write_bytes(b"DSG inside work")
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as server:
            server.bind(("127.0.0.1",0))
            server.listen(1)
            server.settimeout(8)
            port=server.getsockname()[1]
            with subprocess.Popen([sys.executable,"-I","-S","-B",__file__,"--child",str(folder),str(port)]) as process:
                with server.accept()[0] as connection:
                    connection.settimeout(3)
                    with connection.makefile("rb") as stream:
                        payload=stream.read(len(b"DSG startup witness"))
                    if payload!=b"DSG startup witness":
                        raise RuntimeError("Wrong loopback payload")
                    connection.sendall(b"+")
                if process.wait(timeout=5)!=0:
                    raise RuntimeError("Witness child failed")
                if ((work/"own-touch.bin").read_bytes()!=b"DSG inside work" or
                    (folder/"outside-work.bin").read_bytes()!=payload):
                    raise RuntimeError("Witness file readback differs")
                result=dict(pid=os.getpid(),parentPid=os.getppid(),image=Path(sys.executable).name,
                            work=str(work),childPid=process.pid,loopbackPort=port,
                            payloadSha256=sha256(payload).hexdigest(),registryKeyRead=r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion",nativeAdmissionRequested=False,
                            pixInsightStarted=False)
                with receipt.open("x",encoding="utf-8") as file:
                    json.dump(result,file,sort_keys=True,indent=2)
                    file.write("\n")


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--child":
        child(Path(sys.argv[2]),int(sys.argv[3]))
    else:
        main(Path(sys.argv[1]),Path(sys.argv[2]))
