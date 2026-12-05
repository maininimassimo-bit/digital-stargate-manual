"""Observe allocation in named F06 output trees and global free bytes on C and O."""
import argparse
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import stat
import time


class NativeAllocation:
    def __init__(self):
        dll=c.WinDLL("kernel32",use_last_error=True)
        self.call=dll.GetCompressedFileSizeW
        self.call.argtypes=[w.LPCWSTR,c.POINTER(w.DWORD)]
        self.call.restype=w.DWORD

    def __call__(self,file):
        high=w.DWORD()
        c.set_last_error(0)
        low=self.call(str(file),c.byref(high))
        status=c.get_last_error()
        if low==0xffffffff and status:
            if status in (2,3):
                raise FileNotFoundError(file)
            raise c.WinError(status)
        return (high.value<<32)|low


def ordinary(path):
    item=path.lstat()
    if item.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"{path}: reparse point")
    return item


class Observer:
    def __init__(self,roots):
        self.allocate=NativeAllocation()
        self.roots={}
        for path in roots:
            p=path.absolute()
            if p.drive.casefold()!="o:" or p==Path("O:/") or p.resolve(strict=True)!=p:
                raise ValueError("Expected an exact ordinary tree on O:")
            if any(ordinary(parent).st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT for parent in p.parents):
                raise ValueError("A root ancestor redirects")
            if any(p.is_relative_to(r) or r.is_relative_to(p) for r in self.roots):
                raise ValueError("Observer roots overlap")
            self.roots[p]=self.identity(p)

    @staticmethod
    def identity(path):
        item=ordinary(path)
        if not stat.S_ISDIR(item.st_mode):
            raise ValueError("The fixed observation root must be a directory")
        return item.st_dev,item.st_ino,item.st_birthtime_ns

    def measure_tree(self,root):
        stack=[root]
        count=total=disappeared=0
        while stack:
            current=stack.pop()
            try:
                children=list(current.iterdir())
            except FileNotFoundError:
                disappeared+=1
                continue
            for child in children:
                try:
                    value=ordinary(child)
                    if stat.S_ISDIR(value.st_mode):
                        stack.append(child)
                    elif stat.S_ISREG(value.st_mode) and value.st_nlink==1:
                        total+=self.allocate(child)
                        count+=1
                    else:
                        raise ValueError(f"{child}: cannot assign allocation independently")
                except FileNotFoundError:
                    disappeared+=1
        return dict(allocatedBytes=total,regularFiles=count,disappearedDuringWalk=disappeared)

    def sample(self):
        record={}
        for slot,(root,identity) in enumerate(self.roots.items(),1):
            if self.identity(root)!=identity:
                raise ValueError("Observation root identity changed")
            row=self.measure_tree(root)
            if self.identity(root)!=identity:
                raise ValueError("Observation root identity changed")
            record[str(slot)]=row
        return dict(utc=datetime.now(timezone.utc).isoformat(),
                    volumeFreeBytes={letter:shutil.disk_usage(letter+":\\").free for letter in ("C","O")},
                    observedOutputTrees=record)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,action="append",required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--samples",type=int,default=10)
    parser.add_argument("--interval",type=float,default=2)
    args=parser.parse_args()
    if not (1<=args.samples<=600 and 0.25<=args.interval<=10
            and args.samples*args.interval<=1200):
        parser.error("Choose a bounded sample interval and duration")
    if any(args.output.resolve().is_relative_to(root.resolve()) for root in args.root):
        parser.error("The observer report must be written outside measured trees")
    observer=Observer(args.root)
    with args.output.open("x",encoding="utf-8",newline="\n",buffering=1) as out:
        out.write(json.dumps(dict(schema="BKL051_F06_STORAGE_OBSERVER_SAMPLES_V1",
                                  authenticatedAdmissionImplied=False,
                                  boundRootCount=len(args.root),volumeDeltasAttributedToProcess=False))+"\n")
        for index in range(args.samples):
            if index:
                time.sleep(args.interval)
            out.write(json.dumps(observer.sample())+"\n")


if __name__=="__main__":
    main()
