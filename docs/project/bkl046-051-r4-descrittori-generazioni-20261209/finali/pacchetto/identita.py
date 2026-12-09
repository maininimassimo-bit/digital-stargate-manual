"""Verify the NTFS registry namespace and the identity of the already acquired lock."""
from contextlib import contextmanager, ExitStack
from pathlib import Path


def require(ok, label):
    if not ok:
        raise ValueError(label)


@contextmanager
def bound_state(path, expected_state_chain, expected_lock, api, types):
    """Keep ancestors pinned until the caller closes its own exclusive lock."""
    state = Path(path)
    chain = (*reversed(state.parents), state)
    require(state.is_absolute() and len(chain) == len(expected_state_chain), "R4_BIND_STATE_PATH")
    require(expected_state_chain and expected_state_chain[-1][0] == expected_lock[0], "R4_BIND_VOLUME")
    with ExitStack() as stack:
        for location, identity in zip(chain, expected_state_chain, strict=True):
            held = stack.enter_context(api.directory(location))
            require(api.identity(held) == identity, "R4_BIND_STATE_IDENTITY")

        def verify_held_lock(lock_handle):
            require(api.identity(lock_handle) == expected_lock, "R4_BIND_LOCK_IDENTITY")
            standard = api.info(lock_handle, 1, types["StandardInfo"])
            basic = api.info(lock_handle, 0, types["BasicInfo"])
            require(not standard.directory and not standard.delete_pending and standard.links == 1
                    and not basic.attributes & 0x400, "R4_BIND_LOCK_KIND")

        yield verify_held_lock

