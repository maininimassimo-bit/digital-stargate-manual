"""Accept the one bounded launch configuration in the protected elevated process."""
import ctypes as ct
from hashlib import sha256
from pathlib import Path
import socket
import sys


ROOT=Path(__file__).resolve().parent
INSTALL=Path("C:/ProgramData/DSG-DECam-V4/controller-composition-r5")
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
CHANNEL=ROOT/"canale-avvio.py"
CHANNEL_PIN="1c176c988aacc5e52099e2110b3c07a9e679a598fbc479c203e50769088d1bc7"
CONTROLLER=INSTALL/"BKL046-MARS-DECam-Composizione-Amministrativa-R5-Avvio-20261210/controllore.py"
CONTROLLER_PIN="b0bdc5b30943bf30541c7b49bd5386bba6ed076562315dacf443ae1372850589"


def load(path,pin):
    if path.resolve(strict=True)!=path or path.stat().st_nlink!=1:
        raise ValueError("DECAM_CONTROLLER_ENTRY_PATH")
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("DECAM_CONTROLLER_ENTRY_PIN")
    module={"__name__":"pinned_controller_entry","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),module)
    return module


def main(nonce,pid,created):
    if (ROOT.parent!=INSTALL or Path(sys.executable)!=PYTHON or not ct.windll.shell32.IsUserAnAdmin()
            or socket.gethostname().casefold()!="dsg-shared"):
        raise ValueError("DECAM_CONTROLLER_ENTRY_CONTEXT")
    channel=load(CHANNEL,CHANNEL_PIN)
    controller=load(CONTROLLER,CONTROLLER_PIN)
    with channel["accept_config"](nonce,int(pid),created) as (wire,ready):
        config=controller["configuration"](wire)
        if config["nonce"]!=nonce:
            raise ValueError("DECAM_CONTROLLER_ENTRY_NONCE")
        controller["production"](config,ready)


if __name__=="__main__":
    try:
        if len(sys.argv)!=4:
            raise ValueError("DECAM_CONTROLLER_ENTRY_ARGUMENTS")
        main(*sys.argv[1:])
    except (OSError,ValueError,TypeError,KeyError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_CONTROLLER_ENTRY_FAILED",file=sys.stderr)
        raise SystemExit(13)
