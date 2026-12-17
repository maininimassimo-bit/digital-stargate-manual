"""Require a live observer both before a durable marker and before the SCM call."""
from concurrent.futures import Future
from threading import Thread
from time import monotonic


def run_guarded(watch, publish_and_dispatch, *, validate, bind_boundaries, filetime,
                ready_seconds=5, terminal_seconds=55):
    """bind_boundaries sets separate callbacks for marker creation and SCM start."""
    prepared, completed = Future(), Future()
    deadline = monotonic() + terminal_seconds

    def ready():
        prepared.set_result(filetime())

    def collect():
        try:
            observation = watch(ready)
            if not prepared.done():
                raise ValueError("PJSR_RESUME_READINESS_MISSING")
            completed.set_result(observation)
        except Exception as error:
            completed.set_exception(error)
            if not prepared.done():
                prepared.set_exception(error)

    def verify_alive():
        if completed.done():
            completed.result()
            raise ValueError("PJSR_RESUME_OBSERVER_TERMINAL_BEFORE_DISPATCH")
        if monotonic() >= deadline:
            raise ValueError("PJSR_RESUME_DISPATCH_DEADLINE")

    Thread(target=collect, name="PJSR resume observer", daemon=True).start()
    try:
        prepared_at = prepared.result(timeout=ready_seconds)
    except TimeoutError as error:
        raise ValueError("PJSR_RESUME_OBSERVER_NOT_READY") from error

    validate()
    verify_alive()

    def before_start():
        # This also runs after the durable dispatch marker has been reread.
        verify_alive()
        launched_at = filetime()
        if launched_at < prepared_at:
            raise ValueError("PJSR_RESUME_DISPATCH_CLOCK")
        launch_times.append(launched_at)

    launch_times = []
    bind_boundaries(verify_alive, before_start)
    publish_and_dispatch()
    if len(launch_times) != 1:
        raise ValueError("PJSR_RESUME_DISPATCH_COUNT")
    try:
        answer = completed.result(timeout=max(0, deadline - monotonic()))
    except TimeoutError as error:
        raise ValueError("PJSR_RESUME_NO_TERMINAL_EVIDENCE_AFTER_DISPATCH") from error
    created = int(answer["observation"]["process"]["createdFiletime"])
    stopped_at = answer["observedStopFiletime"]
    dispatched_at = launch_times[0]
    if not dispatched_at <= created <= stopped_at <= filetime():
        raise ValueError("PJSR_RESUME_OBSERVATION_ORDER")
    return {"readyFiletime": prepared_at, "dispatchFiletime": dispatched_at, **answer}
