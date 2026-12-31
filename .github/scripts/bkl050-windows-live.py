"""Observe UIA notifications only within the marked test browser window."""
import json
import os
import re
import sys
import time

sys.coinit_flags = 0
import comtypes.client as client
from comtypes import COMObject

marker = sys.argv[1]
if not re.fullmatch(r"BKL050-[0-9a-f-]{36}", marker) or not re.fullmatch(
        r"DSG_BKL050_[a-f0-9]{32}", os.environ.get("DSG_UIA_DESKTOP", "")):
    raise RuntimeError("Run via the isolated desktop launcher")
u = client.GetModule("UIAutomationCore.dll")
api = client.CreateObject(u.CUIAutomation, interface=u.IUIAutomation)
windows = api.GetRootElement().FindAll(u.TreeScope_Children, api.CreateTrueCondition())
window, = (w for i in range(windows.Length) if (w := windows.GetElement(i)).CurrentName.startswith(marker))


class Handler(COMObject):
    _com_interfaces_ = [u.IUIAutomationEventHandler]

    def HandleAutomationEvent(self, sender, event):
        setting = sender.GetCurrentPropertyValue(u.UIA_LiveSettingPropertyId)
        if setting not in (1, 2):
            return
        names = [sender.CurrentName or ""]
        children = sender.FindAll(u.TreeScope_Descendants, api.CreateTrueCondition())
        names.extend(children.GetElement(i).CurrentName or "" for i in range(children.Length))
        print(json.dumps([setting, names]), flush=True)


handler = Handler()
api.AddAutomationEventHandler(u.UIA_LiveRegionChangedEventId, window, u.TreeScope_Subtree, None, handler)
try:
    print("ready", flush=True)
    time.sleep(8)
finally:
    api.RemoveAutomationEventHandler(u.UIA_LiveRegionChangedEventId, window, handler)
