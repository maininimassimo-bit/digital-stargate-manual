"""Extract and build the three official WFC3 parallel CTE routines."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

SOURCE_SHA = "18aefd8acf771b8f878e703a03aa66dbc9c8e2ce79d8c843be7b908f69e8cade"
PRELUDE = """/* Bridge for the STScI WFC3 Y-CTE routines; see upstream LICENSE. */
#include <math.h>
#include <stdlib.h>
#define RAZ_ROWS 2070
#define XAMP_SCI_DIM 2048
#define WsMAX 999
#define NITMAX 299
#define WF3_OK 0
#define ERROR_RETURN 2
static int status = WF3_OK;
#define trlmessage(...) ((void)0)
#define trlerror(...) (status=ERROR_RETURN)

"""


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def generate(src):
    if digest(src) != SOURCE_SHA:
        raise ValueError("Upstream source hash mismatch")
    upstream = src.read_text(encoding="utf-8")
    start = upstream.index("int rm_rnZ_colj(double")
    end = upstream.index("/*\n * This routine dynamically determines the noise",start)
    core = upstream[start:end]
    signature = "int sub_ctecor_v2c(float *pixz_raz,"
    if core.count(signature) != 1 or core.count("RAZ_COLS") != 5:
        raise ValueError("Unexpected width/entry anchors")
    return PRELUDE+core.replace(signature,"int sub_ctecor_v2c(int width, float *pixz_raz,").replace(
        "RAZ_COLS","width")


def main():
    source, compiler, destination = map(Path,sys.argv[1:])
    destination.mkdir(parents=True,exist_ok=True)
    c_file=destination/"cte_core.c"
    c_file.write_text(generate(source),encoding="utf-8",newline="\n")
    dll=destination/"cte_core.dll"
    flags=["-std=c11","-O2","-ffp-contract=off","-shared","-Wl,--export-all-symbols"]
    subprocess.run([str(compiler),*flags,str(c_file),"-o",str(dll)],check=True)
    print("C",digest(c_file))
    print("DLL",digest(dll))
    print("CC",digest(compiler))


if __name__=="__main__":
    main()
