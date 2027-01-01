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
match = api.CreatePropertyCondition(u.UIA_ControlTypePropertyId, u.UIA_HyperlinkControlTypeId)
paired = os.environ.get("DSG_UIA_PAIRED") == "1"
if paired:
    cache = api.CreateCacheRequest()
    for prop in (u.UIA_NamePropertyId, u.UIA_ClassNamePropertyId, u.UIA_HasKeyboardFocusPropertyId,
                 u.UIA_AriaPropertiesPropertyId):
        cache.AddProperty(prop)
    links = root.FindAllBuildCache(u.TreeScope_Descendants, match, cache)
else:
    links = root.FindAll(u.TreeScope_Descendants, match)


def attributes_of(link, cached):
    get = link.GetCachedPropertyValue if cached else link.GetCurrentPropertyValue
    attributes = get(u.UIA_AriaPropertiesPropertyId) or ""
    current = [item[8:] for item in attributes.split(";") if item.startswith("current=")]
    if len(current) > 1:
        raise RuntimeError("Ambiguous current state")
    name = link.CachedName if cached else link.CurrentName
    focus = link.CachedHasKeyboardFocus if cached else link.CurrentHasKeyboardFocus
    return [name, bool(focus), current[0] if current else None]


def read(cached):
    rows = []
    for i in range(links.Length):
        link = links.GetElement(i)
        classes = ((link.CachedClassName if cached else link.CurrentClassName) or "").split()
        if scope == "primary" and not {"dsg-enterprise-nav__brand", "dsg-enterprise-nav__link"}.intersection(classes):
            continue
        rows.append((i, attributes_of(link, cached)))
    return rows


if paired:
    cached = dict(read(True))
    live = dict(read(False))
    # Limit diagnostic details to links identified as navigation links in the same collection.
    missing = []
    for i in live.keys() - cached.keys():
        item = links.GetElement(i)
        missing.append(dict(liveName=live[i][0], cachedClass=item.CachedClassName,
                            cachedProperties=attributes_of(item, True)))
    print(json.dumps(dict(cached=list(cached.values()), live=list(live.values()), missing=missing)))
else:
    print(json.dumps([row for _, row in read(False)]))
