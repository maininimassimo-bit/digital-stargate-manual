"""Temporary SCM witness. It can write only its named qualification key."""
import csv
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
import winreg

HOME = Path(__file__).resolve().parent
SCM = Path(r'C:\Program Files\DSG-MARS-v12-Signer\service_scm.py')
SCM_SHA = '853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332'
ROOT = r'SOFTWARE\DSG-R4-Policy-Qualification'


def token_facts(expected):
    kernel = ct.WinDLL('kernel32', use_last_error=True)
    advapi = ct.WinDLL('advapi32', use_last_error=True)
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.ProcessIdToSessionId.argtypes = [w.DWORD, ct.POINTER(w.DWORD)]
    advapi.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE)]
    advapi.IsTokenRestricted.argtypes = [w.HANDLE]
    advapi.IsTokenRestricted.restype = w.BOOL
    token = w.HANDLE()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 8, ct.byref(token)):
        raise ct.WinError(ct.get_last_error())
    try:
        session = w.DWORD()
        if not kernel.ProcessIdToSessionId(os.getpid(), ct.byref(session)):
            raise ct.WinError(ct.get_last_error())
        if not advapi.IsTokenRestricted(token) or session.value != 0:
            raise ValueError('QUALIFICATION_RESTRICTED_SESSION_REQUIRED')
    finally:
        kernel.CloseHandle(token)
    utility = Path(os.environ['SystemRoot']) / 'System32/whoami.exe'
    output = subprocess.run([str(utility), '/user', '/fo', 'csv', '/nh'], stdin=subprocess.DEVNULL,
                            capture_output=True, check=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
    records = list(csv.reader(output.stdout.decode('ascii').splitlines()))
    if len(records) != 1 or len(records[0]) != 2 or records[0][1] != expected:
        raise ValueError('QUALIFICATION_SERVICE_SID')
    return {'session': 0, 'restricted': True, 'serviceSidVerified': True}


def denied(key, access):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, access | winreg.KEY_WOW64_64KEY):
            raise ValueError('QUALIFICATION_UNEXPECTED_ACCESS')
    except PermissionError as error:
        if error.winerror != 5:
            raise
        return error.winerror


def qualify(nonce, service):
    prefix = ROOT + '\\' + nonce
    view = winreg.KEY_WOW64_64KEY
    expected = 'S-1-5-80-' + '-'.join(map(str, struct.unpack('<5I', sha1(service.upper().encode('utf-16le')).digest())))
    result = token_facts(expected)
    target = prefix + r'\Publisher'
    value = 'DSG-R4-QUALIFICATION:' + nonce
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, target, 0, view | winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        if winreg.QueryValueEx(key, 'RegistryIdentity') != ('UNINITIALIZED', winreg.REG_SZ):
            raise ValueError('QUALIFICATION_BASELINE')
        winreg.SetValueEx(key, 'RegistryIdentity', 0, winreg.REG_SZ, value)
        winreg.FlushKey(key)
        if winreg.QueryValueEx(key, 'RegistryIdentity') != (value, winreg.REG_SZ):
            raise ValueError('QUALIFICATION_READBACK')
    result.update(policyWritten=True, policyReadBack=True,
                  createSubkeyDenied=denied(target, winreg.KEY_CREATE_SUB_KEY),
                  writeDaclDenied=denied(target, 0x40000),
                  siblingWriteDenied=denied(prefix + r'\Sibling', winreg.KEY_SET_VALUE),
                  productionTouched=False, pixInsightStarted=False)
    return result


def main():
    service, nonce = sys.argv[1:]
    if (re.fullmatch(r'[a-f0-9]{32}', nonce) is None or service != 'DSGR4Qual' + nonce or
            HOME.name != 'DSG-R4-Policy-Qualification-' + nonce or HOME.parent != Path(os.environ['ProgramData']) or
            os.environ.get('COMPUTERNAME', '').upper() != 'DSG-SHARED'):
        raise ValueError('QUALIFICATION_SCOPE')
    data = SCM.read_bytes()
    if sha256(data).hexdigest() != SCM_SHA:
        raise ValueError('QUALIFICATION_DISPATCH_PIN')
    dispatcher = runpy.run_path(str(SCM))
    dispatch = dispatcher['dispatch']
    dispatch.__globals__['NAME'] = service

    def prepare():
        def workload(stop):
            with (HOME / 'service' / 'witness.json').open('x', encoding='utf-8') as stream:
                json.dump(qualify(nonce, service), stream, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            stop.set()
        return workload

    sys.exit(dispatch(prepare))


if __name__ == '__main__':
    main()
