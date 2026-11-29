import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collaudo import load,COORD_SHA
co=load(Path(os.environ["DSG_IGAPS_TEST_COORD"]),"r4_verified",COORD_SHA)
args=sys.argv[1:]
if args!=["--milestone","BKL-046","--operation","BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001",
          "--guardian","--identity-v2"]:
    raise ValueError("Unexpected replica guardian arguments")
state=Path(os.environ["DSG_IGAPS_TEST_STATE"])
if state.name!="state-replica":
    raise ValueError("Expected replica state")
sys.exit(co.serve_bound("BKL-046",args[3],state,lambda:[],os.getppid))
