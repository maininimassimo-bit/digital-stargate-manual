from itertools import count
from pathlib import Path
import runpy
from threading import Event, current_thread


def trial(scenario, run_guarded):
    finished = Event()
    observer = []
    calls = []
    boundaries = {}
    filetime = lambda: next(clock)
    clock = count(1001)

    def watch(ready):
        observer.append(current_thread())
        ready()
        assert finished.wait(2)
        if scenario != "success":
            raise ValueError("observer failed")
        return {"observation": {"process": {"createdFiletime": 1003}}, "observedStopFiletime": 1004}

    def stop_observer():
        finished.set()
        observer[0].join(2)
        assert not observer[0].is_alive()

    def validate():
        if scenario == "during-validation":
            stop_observer()

    def bind(marker, start):
        boundaries.update(marker=marker, start=start)

    def publish_and_dispatch():
        if scenario == "before-marker":
            stop_observer()
        boundaries["marker"]()
        calls.append("marker")
        if scenario == "after-marker":
            stop_observer()
        boundaries["start"]()
        calls.append("start")
        if scenario == "success":
            # Make the next local time reading at least the simulated stop time.
            next(clock)
            stop_observer()

    try:
        result = run_guarded(watch, publish_and_dispatch, validate=validate,
                             bind_boundaries=bind, filetime=filetime)
    except ValueError as exc:
        assert str(exc) == "observer failed" and scenario != "success", exc
    else:
        assert scenario == "success" and result["dispatchFiletime"] == 1002, result
    expected = {"during-validation": [], "before-marker": [],
                "after-marker": ["marker"], "success": ["marker", "start"]}
    assert calls == expected[scenario], calls
    return calls


if __name__ == "__main__":
    run = runpy.run_path(str(Path(__file__).with_name("confine.py")))["run_guarded"]
    for case in ("during-validation", "before-marker", "after-marker", "success"):
        print(case, trial(case, run))
