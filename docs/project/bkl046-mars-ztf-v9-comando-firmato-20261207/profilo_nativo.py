"""Derive the visible PixInsight command and slot files without starting the application."""
from pathlib import PureWindowsPath


def slot_leaves(slot):
    if type(slot) is not int or not 2 <= slot <= 256:
        raise ValueError("ZTF_NATIVE_PROFILE_SLOT")
    return (
        f"core-{slot:03d}-pxi.settings",
        f"filters-{slot:03d}-pxi.xspd",
        f"white-references-{slot:03d}-pxi.xspd",
    )


def build_argv(executable, startup, slot):
    slot_leaves(slot)
    paths = (PureWindowsPath(executable), PureWindowsPath(startup))
    if (paths[0].name.casefold() != "pixinsight.exe" or paths[1].suffix.casefold() != ".js" or
        any(not path.is_absolute() or len(path.drive) != 2 or ".." in path.parts or
            any(char in str(path) for char in ',"\r\n\0') for path in paths)):
        raise ValueError("ZTF_NATIVE_PROFILE_ARGV")
    return (str(paths[0]), f"--new={slot}", "--automation-mode", "--no-startup-scripts",
            "--no-focus-stealing", f"--run={paths[1]}")
