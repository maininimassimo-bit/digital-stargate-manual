"""Join the protected stage reads to one handle-owned Windows window."""
from contextlib import contextmanager
from types import SimpleNamespace


@contextmanager
def hold_evidence(*, stage, stage_id, custody, process, window_factory, read_owned_console):
    with custody(stage, stage_id) as files:
        window = window_factory(process)

        def snapshot():
            hwnd = window._same()
            return dict(window.identity, hwnd=hwnd)

        def read_console():
            before = snapshot()
            text = read_owned_console(window)
            if snapshot() != before:
                raise ValueError("N11B_WINDOWS_CONSOLE_OWNER_CHANGED")
            return text

        def capture():
            frame = window.capture_bmp()
            if len(frame) <= 54 or len(set(frame[54:])) < 8:
                raise ValueError("N11B_WINDOWS_FRAME_INSUFFICIENT")
            return frame

        yield SimpleNamespace(read_receipt=files.read_receipt, read_pjsr_log=files.read_pjsr_log,
                              snapshot=snapshot, read_console=read_console, capture=capture,
                              close_original_once=window.request_close_once)
