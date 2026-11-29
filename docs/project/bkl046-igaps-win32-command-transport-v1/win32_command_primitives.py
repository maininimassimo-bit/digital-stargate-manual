"""Deliver one frozen Primary2048 command to a reviewed, owned GUI control."""

import ctypes as ct
from ctypes import wintypes as wt
from hashlib import sha256
import json
from pathlib import Path
import re

from owned_window import WindowCallback, bind, check, get_owner, is_visible, require, ui


enumerate_children = bind(ui, "EnumChildWindows", [wt.HWND, WindowCallback, wt.LPARAM], wt.BOOL)
read_class = bind(ui, "GetClassNameW", [wt.HWND, wt.LPWSTR, ct.c_int], ct.c_int)
control_id = bind(ui, "GetDlgCtrlID", [wt.HWND], ct.c_int)
is_enabled = bind(ui, "IsWindowEnabled", [wt.HWND], wt.BOOL)
style = bind(ui, "GetWindowLongW", [wt.HWND, ct.c_int], wt.LONG)
ancestor = bind(ui, "GetAncestor", [wt.HWND, wt.UINT], wt.HWND)
send = bind(ui, "SendMessageTimeoutW", [
    wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, ct.POINTER(ct.c_size_t)
], wt.LPARAM)
post = bind(ui, "PostMessageW", [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM], wt.BOOL)
PIN = re.compile(r"[0-9a-f]{64}")
HANDLE = re.compile(r"[1-9][0-9]{0,19}")


def checked_message(hwnd, message, wparam=0, lparam=0):
    answer = ct.c_size_t()
    check(send(hwnd, message, wparam, lparam, 3, 700, ct.byref(answer)))
    return answer.value


def edit_contents(hwnd):
    length = checked_message(hwnd, 0x000E)
    require(length <= 1024, "TRANSPORT_COMMAND_FIELD_BOUND")
    text = ct.create_unicode_buffer(length + 1)
    amount = checked_message(hwnd, 0x000D, len(text), ct.addressof(text))
    require(amount == length, "TRANSPORT_COMMAND_FIELD_CHANGED")
    return text.value


def locate_reviewed_edit(window, selector):
    require(set(selector) == {"hwnd", "className", "controlId"}
            and type(selector["hwnd"]) is str and HANDLE.fullmatch(selector["hwnd"])
            and type(selector["controlId"]) is int, "TRANSPORT_CONTROL_SELECTOR")
    expected = int(selector["hwnd"])
    owner = int(window["hwnd"])
    candidates = []
    visits = []

    @WindowCallback
    def inspect(hwnd, _):
        visits.append(hwnd)
        if len(visits) > 256:
            return False
        if hwnd == expected:
            candidates.append(hwnd)
        return True

    enumerate_children(owner, inspect, 0)
    require(len(visits) <= 256 and candidates == [expected], "TRANSPORT_COMMAND_CONTROL_MISSING")
    pid = wt.DWORD()
    classname = ct.create_unicode_buffer(256)
    value = style(expected, -16)
    require(value and not value & (0x0020 | 0x0800 | 0x0004)
            and is_visible(expected) and is_enabled(expected)
            and get_owner(expected, ct.byref(pid)) and pid.value == window["pid"]
            and ancestor(expected, 2) == owner and read_class(expected, classname, len(classname))
            and (classname.value == "Edit" or classname.value.startswith("WindowsForms10.EDIT."))
            and classname.value == selector["className"] and control_id(expected) == selector["controlId"],
            "TRANSPORT_COMMAND_CONTROL_FOREIGN")
    return expected


