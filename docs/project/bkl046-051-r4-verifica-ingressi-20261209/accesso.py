"""Probe current-token access masks without writing files or machine policy."""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import winreg


def open_probe(path, access, directory=False):
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    create=kernel.CreateFileW
    create.argtypes=(wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,
                     wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
    create.restype=wintypes.HANDLE
    close=kernel.CloseHandle
    close.argtypes=(wintypes.HANDLE,)
    close.restype=wintypes.BOOL
    flags=0x00200000 | (0x02000000 if directory else 0)
    handle=create(str(path),access,7,None,3,flags,None)
    if handle==ctypes.c_void_p(-1).value:
        return ctypes.get_last_error()
    if not close(handle):
        raise ctypes.WinError(ctypes.get_last_error())
    return 0


def registry_probe():
    for path in (r'SOFTWARE\DigitalStarGate\PixInsight\R4',r'SOFTWARE\DigitalStarGate\PixInsight',
                 r'SOFTWARE\DigitalStarGate',r'SOFTWARE'):
        try:
            flags=winreg.KEY_QUERY_VALUE|winreg.KEY_WOW64_64KEY
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,path,0,flags):
                pass
        except FileNotFoundError:
            continue
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,path,0,flags|winreg.KEY_CREATE_SUB_KEY|winreg.KEY_SET_VALUE):
                return {'firstExistingKey':path,'writeAccessProbeWinError':0}
        except PermissionError as error:
            return {'firstExistingKey':path,'writeAccessProbeWinError':error.winerror}
    raise ValueError('No readable HKLM SOFTWARE ancestor')


if __name__=='__main__':
    if os.environ.get('COMPUTERNAME','').casefold()!='dsg-shared':
        raise ValueError('Run on DSG-Shared')
    root=Path('K:/DigitalStarGate/pixinsight-coordination-20261114-r1')
    lock=root/'state/host.lock'
    result={'rootReadAttributesWinError':open_probe(root,0x80,True),
            'rootAddFileAndDirectoryWinError':open_probe(root,0x06,True),
            'lockReadAttributesWinError':open_probe(lock,0x80),
            'lockWriteAttributesWinError':open_probe(lock,0x180),
            'machineRegistry':registry_probe(),
            'attributesWritten':False,'filesWritten':False,'machinePolicyWritten':False}
    print(json.dumps(result,sort_keys=True))
