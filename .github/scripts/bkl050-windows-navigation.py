"""Observe navigation links only within the marked test browser window."""
import json
import os
import re
import sys

sys.coinit_flags = 0
import comtypes.client as client

marker = sys.argv[1]
if not re.fullmatch(r"BKL050-[0-9a-f-]{36}", marker) or not re.fullmatch(
        r"DSG_BKL050_[a-f0-9]{32}", os.environ.get("DSG_UIA_DESKTOP", "")):
    raise RuntimeError("Run via the isolated desktop launcher")
u = client.GetModule("UIAutomationCore.dll")
api = client.CreateObject(u.CUIAutomation, interface=u.IUIAutomation)
windows = api.GetRootElement().FindAll(u.TreeScope_Children, api.CreateTrueCondition())
window, = (w for i in range(windows.Length) if (w := windows.GetElement(i)).CurrentName.startswith(marker))


scope = sys.argv[2]
if scope not in ("primary", "drawer"):
    raise ValueError("Invalid scope")
root = window
if scope == "drawer":
    dialogs = window.FindAll(u.TreeScope_Descendants, api.CreatePropertyCondition(
        u.UIA_NamePropertyId, "Navigazione completa"))
    if dialogs.Length != 1:
        raise RuntimeError(f"Expected one marked dialog, got {dialogs.Length}")
    root = dialogs.GetElement(0)
links = root.FindAll(u.TreeScope_Descendants, api.CreatePropertyCondition(
    u.UIA_ControlTypePropertyId, u.UIA_HyperlinkControlTypeId))
rows = []
for i in range(links.Length):
    link = links.GetElement(i)
    classes = (link.CurrentClassName or "").split()
    if scope == "primary" and not {"dsg-enterprise-nav__brand", "dsg-enterprise-nav__link"}.intersection(classes):
        continue
    attributes = link.GetCurrentPropertyValue(u.UIA_AriaPropertiesPropertyId) or ""
    current = [item[8:] for item in attributes.split(";") if item.startswith("current=")]
    if len(current) > 1:
        raise RuntimeError("Ambiguous current state")
    rows.append([link.CurrentName, bool(link.CurrentHasKeyboardFocus), current[0] if current else None])
print(json.dumps(rows))
