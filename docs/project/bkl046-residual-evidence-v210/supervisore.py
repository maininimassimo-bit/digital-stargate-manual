"""Publish the one-shot helper handoff while the observed Windows handles remain open."""
from hashlib import sha256
import json
import os
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def publish_handoff(
    directory, launch, science, build_context, verify_generation, verify_helper_code,
    *, pin_helper, observer, read_stable, now_ms,
):
    """Return a bootstrap acknowledgement only after stable publication and fresh checks."""
    require(directory.is_absolute() and directory.resolve(strict=True) == directory,
            "handoff directory must be exact")
    require(not (directory / "helper-ready.tmp").exists(), "unfinished helper announcement")
    nonce = launch["launchNonce"]
    lease = launch["binding"]
    generation = launch["generation"]
    require(re.fullmatch(r"[a-f0-9]{64}", generation) is not None, "invalid generation")
    require(type(launch["helperPid"]) is int and lease["pid"] == science["pid"]
            and lease["creationFiletime"] == str(science["creationFiletime"]),
            "launch does not bind the scientific process")

    with pin_helper(directory, nonce, science, observer, read_stable) as (helper, current):
        require(helper["helperPid"] == launch["helperPid"], "helper does not match ExternalProcess")
        context = build_context(lease.copy(), helper.copy())
        context_binding = context["binding"]
        require(all(context_binding.get(key) == value for key, value in lease.items())
                and context_binding.get("peerPid") == science["pid"]
                and all(context_binding.get(key) == helper[key]
                        for key in ("helperPid", "helperCreationFiletime")), "authority context mismatch")

        def verify():
            require(verify_helper_code(helper, launch["helperSha256"]) is True,
                    "helper code changed")
            require(verify_generation(context) == generation, "authority generation changed")
            current()

        verify()
        issued = now_ms()
        expires = issued + 15000
        value = dict(schema="BKL046_DRIZZLE_LAYOUT_HELPER_HANDOFF_V1", scope="CANONICAL_LAYOUT_ONLY",
                     context=context, binding=lease, output=str(directory / "output"),
                     notBeforeMs=issued, expiresMs=expires)
        raw = (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()
        require(len(raw) <= 8192, "handoff extent")
        staged = directory / "handoff.tmp"
        final = directory / "handoff.json"
        require(not os.path.lexists(final), "handoff already published")
        with staged.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        verify()
        require(issued <= now_ms() < expires, "handoff expired before publication")
        # A collision must preserve the file created by the other writer.
        os.link(staged, final)
        staged.unlink()
        published = read_stable(final, limit=8192)
        require(published[0] == raw, "handoff publication readback differs")
        verify()
        require(read_stable(final, limit=8192) == published, "handoff changed after publication")
        require(issued <= now_ms() < expires, "handoff expired after publication")
        return dict(helper, launchNonce=nonce, reservation=lease["reservation"],
                    descriptorSha256=lease["descriptorSha256"], generation=generation,
                    sha256=sha256(raw).hexdigest())
