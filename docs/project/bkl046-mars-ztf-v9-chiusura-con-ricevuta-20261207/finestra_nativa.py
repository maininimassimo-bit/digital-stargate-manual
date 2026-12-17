"""Read and revalidate the visible main window associated with a held process."""
import ctypes as ct
from ctypes import wintypes as w
from time import monotonic, sleep

user = ct.WinDLL("user32", use_last_error=True)
visit = ct.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
for name, (args, ret) in {
    "EnumWindows": ([visit,w.LPARAM],w.BOOL),
    "IsWindow": ([w.HWND],w.BOOL),
    "IsWindowVisible": ([w.HWND],w.BOOL),
    "IsWindowEnabled": ([w.HWND],w.BOOL),
    "GetWindowThreadProcessId": ([w.HWND,ct.POINTER(w.DWORD)],w.DWORD),
    "GetWindowTextW": ([w.HWND,w.LPWSTR,ct.c_int],ct.c_int),
    "GetClassNameW": ([w.HWND,w.LPWSTR,ct.c_int],ct.c_int),
    "GetAncestor": ([w.HWND,w.UINT],w.HWND),
    "GetWindow": ([w.HWND,w.UINT],w.HWND),
}.items():
    call=getattr(user,name)
    call.argtypes=args
    call.restype=ret


def require(ok, code):
    if not ok:
        raise ValueError(code)


def owned_visible(pid):
    handles = []

    @visit
    def collect(hwnd, _):
        owner = w.DWORD()
        if user.IsWindowVisible(hwnd) and user.GetWindowThreadProcessId(hwnd,ct.byref(owner)) and owner.value==pid:
            handles.append(hwnd)
        return True

    if not user.EnumWindows(collect,0):
        raise ct.WinError(ct.get_last_error())
    return handles


def describe(hwnd,pid):
    owner = w.DWORD()
    thread=user.GetWindowThreadProcessId(hwnd,ct.byref(owner))
    require(thread and owner.value==pid and user.IsWindow(hwnd) and user.IsWindowVisible(hwnd) and
            user.IsWindowEnabled(hwnd) and user.GetAncestor(hwnd,2)==hwnd and not user.GetWindow(hwnd,4),
            "PJSR_WINDOW_NOT_IDLE_ROOT")
    title = ct.create_unicode_buffer(256)
    class_name = ct.create_unicode_buffer(256)
    count_title=user.GetWindowTextW(hwnd,title,len(title))
    count_class=user.GetClassNameW(hwnd,class_name,len(class_name))
    require(0<count_title<255 and 0<count_class<255,"PJSR_WINDOW_LABEL")
    return dict(hwnd=hwnd,threadId=thread,title=title.value,windowClass=class_name.value)


def bind_window(held_process, original_facts, *, scope, title, check_admission, expected_class=None, seconds=4):
    """Observe the class if unpinned. A discovery observation does not authorize an action."""
    original = dict(original_facts)
    admitted = dict(scope)
    require(type(seconds) in {int,float} and 0<seconds<=12 and 0<len(title)<255 and
            (expected_class is None or 0<len(expected_class)<255) and original["session"]>0 and
            original["session"]==admitted["session"],"PJSR_WINDOW_SCOPE")

    def guard():
        require(check_admission(dict(admitted)) is True,"PJSR_WINDOW_ADMISSION")
        require(held_process.observe()==original,"PJSR_WINDOW_PROCESS_DRIFT")

    deadline=monotonic()+seconds
    while monotonic()<deadline:
        guard()
        handles=owned_visible(original["pid"])
        require(len(handles)<=1,"PJSR_WINDOW_AMBIGUOUS")
        if handles:
            found=describe(handles[0],original["pid"])
            if found["title"]==title:
                require(expected_class is None or found["windowClass"]==expected_class,
                        "PJSR_WINDOW_CLASS_MISMATCH")
                break
        sleep(.05)
    else:
        raise ValueError("PJSR_WINDOW_TITLE_NOT_FOUND")

    snapshot={**original,**found}
    valid=True
    def revalidate():
        nonlocal valid
        require(valid,"PJSR_WINDOW_OBSERVATION_INVALIDATED")
        try:
            guard()
            require(owned_visible(original["pid"])==[found["hwnd"]] and
                    describe(found["hwnd"],original["pid"])==found,"PJSR_WINDOW_CHANGED")
            guard()
        except Exception:
            valid=False
            raise
        return dict(snapshot)

    return revalidate(), revalidate
