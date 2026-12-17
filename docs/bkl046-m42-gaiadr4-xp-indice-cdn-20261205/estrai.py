"""Retrieve only the Gaia DR4 Parquet row groups holding the frozen M42 stars."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import runpy
import sys
import tempfile

INDEX_PIN="4e5f20caf10ffe6435b119ddf4ede658ef585e21e7c4d5d1cbad2a45575ffab1"


def prepare_sparse(stream):
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    io=kernel.DeviceIoControl
    io.argtypes=[wintypes.HANDLE,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,
                 ctypes.POINTER(wintypes.DWORD),ctypes.c_void_p]
    io.restype=wintypes.BOOL
    written=wintypes.DWORD()
    if not io(msvcrt.get_osfhandle(stream.fileno()),0x000900C4,None,0,None,0,ctypes.byref(written),None):
        raise ctypes.WinError(ctypes.get_last_error())


def main():
    directory,runtime,vc,output=map(Path,sys.argv[1:])
    index_raw=(directory/"indice.json").read_bytes()
    if sha256(index_raw).hexdigest()!=INDEX_PIN:
        raise ValueError("Source index pin differs")
    methods=runpy.run_path(str(directory/"indicizza.py"))
    index=json.loads(index_raw)
    etags={row["object"]:row for row in index["footerReceipts"]}
    requirements=defaultdict(list)
    for source,(row,) in index["candidateRows"].items():
        requirements[(row["object"],row["objectSize"],row["rowGroup"])].append(int(source))
    handle=os.add_dll_directory(str(vc))
    sys.path.insert(0,str(runtime))
    import duckdb

    def load(item):
        (path,size,group),sources=item
        actual,size,etag,footer,end=methods["metadata"]((path,size))
        receipt=etags[path]
        if (actual,etag,sha256(footer+end).hexdigest())!=(path,receipt["etag"],receipt["footerSha256"]):
            raise ValueError("CDN object changed")
        with tempfile.TemporaryDirectory(prefix="gaia-xp-rowgroup-") as temp, duckdb.connect(config={"threads":"1"}) as db:
            meta=Path(temp)/"meta.parquet"
            sparse=Path(temp)/"data.parquet"
            meta.write_bytes(b"PAR1"+footer+end)
            fields=("source_id","solution_id","bp_basis_function_id","bp_n_parameters","bp_coefficients",
                    "bp_coefficient_errors","bp_n_relevant_bases","rp_basis_function_id","rp_n_parameters",
                    "rp_coefficients","rp_coefficient_errors","rp_n_relevant_bases","spec_proc_flag")
            raw=db.execute("SELECT path_in_schema,dictionary_page_offset,data_page_offset,total_compressed_size FROM parquet_metadata(?) WHERE row_group_id=?",[str(meta),group]).fetchall()
            spans=[]
            for column,dictionary,page,length in raw:
                if column.split(",")[0] not in fields:
                    continue
                if page is None or length<=0:
                    raise ValueError("Malformed chunk interval")
                first=min(x for x in (dictionary,page) if x is not None and x>=4)
                spans.append((first,first+length))
            if not spans:
                raise ValueError("Missing selected row group")
            merged=[]
            for a,b in sorted(spans):
                if not 4<=a<b<=size-len(footer)-8:
                    raise ValueError(f"Range exceeds data boundary: {path} {group} {a} {b}")
                if merged and a<=merged[-1][1]+32768:
                    merged[-1]=(merged[-1][0],max(merged[-1][1],b))
                else:
                    merged.append((a,b))
            transfer=[]
            with sparse.open("xb") as stream:
                prepare_sparse(stream)
                stream.write(b"PAR1")
                for a,b in merged:
                    payload,_=methods["range_read"](methods["CDN"]+path,a,b-1,size,etag)
                    stream.seek(a)
                    stream.write(payload)
                    transfer.append({"begin":a,"length":len(payload),"sha256":sha256(payload).hexdigest()})
                stream.seek(size-len(footer)-8)
                stream.write(footer+end)
            query="SELECT "+",".join(fields)+" FROM read_parquet(?) WHERE source_id BETWEEN ? AND ? AND source_id IN ("+",".join("?" for _ in sources)+") ORDER BY source_id"
            data=db.execute(query,[str(sparse),min(sources),max(sources),*sources])
            columns=[col[0] for col in data.description]
            rows=[dict(zip(columns,row,strict=True)) for row in data.fetchall()]
            if sorted(row["source_id"] for row in rows)!=sorted(sources):
                raise ValueError("Selected source rows differ")
            diag={"object":path,"rowGroup":group,"etag":etag,"ranges":transfer,"sourceIds":[str(x) for x in sorted(sources)]}
            return diag,rows

    records=[]
    receipts=[]
    with ThreadPoolExecutor(max_workers=4) as executor:
        for record,rows in executor.map(load,requirements.items()):
            receipts.append(record)
            records.extend(rows)
    records.sort(key=lambda row:row["source_id"])
    if len(records)!=44 or len({r["source_id"] for r in records})!=44:
        raise ValueError("Missing or repeated source record")
    for record in records:
        for band in ("bp","rp"):
            n=record[f"{band}_n_parameters"]
            required=(record[f"{band}_coefficients"],record[f"{band}_coefficient_errors"])
            if not all(len(seq)==n for seq in required):
                raise ValueError("XP coefficient dimensions differ")
        record["source_id"]=str(record["source_id"])
        record["solution_id"]=str(record["solution_id"])
    result={"schema":"BKL046_M42_DR4_XP_CDN_SPECTRA_V1","sourceIndexSha256":INDEX_PIN,
            "records":records,"receipts":receipts,"selectedDataBytes":sum(span["length"] for receipt in receipts for span in receipt["ranges"]),
            "calibratedGreenFluxesComputed":False,"coefficientCorrelationsRetrieved":False}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False),file=out)
    handle.close()


if __name__=="__main__":
    main()