"""Sequence the bound N11B operation inside its scientific parent."""
from hashlib import sha256


def need(ok,message):
    if not ok:
        raise ValueError(message)


def supervise(*, adapter, observer, verify_log, context, stage_raw, stage_pin, frame, host):
    """The host owns the authenticated channel, pinned launch and graphical actions."""
    ref, q, _, _ = context
    baseline = host.live_records()
    expected, catalog, _, _ = adapter["admission"](baseline,frame,stage_raw,stage_pin,ref,q)
    command = host.command(baseline,expected,stage_pin)

    def verify_records():
        need(host.live_records()==baseline,"N11B_SEQUENCE_RECORDS")

    verify_records()
    launch_started = host.utc_now()
    with host.start_owned(command) as process:
        native = process.observe()
        identity = ref["handle"](native,"ORIGINAL_HANDLE_RUNNING")
        session = native["session"]

        def verify_running():
            verify_records()
            live=process.observe()
            need(ref["handle"](live,"ORIGINAL_HANDLE_RUNNING")==identity and live["session"]==session,
                 "N11B_SEQUENCE_PROCESS")
            return live

        verify_running()
        host.publish_ticket(baseline,expected,stage_raw,stage_pin,native,verify_running)
        verify_running()

        with host.hold_evidence(process) as evidence:
            receipt = evidence.read_receipt()
            receipt_pin = sha256(receipt).hexdigest()
            current = verify_running()
            pre = adapter["preclose"](context,baseline,frame=expected,stage=stage_raw,stage_pin=stage_pin,
                    native=current,native_receipt=receipt,receipt_pin=receipt_pin,session=session,
                    launch_started=launch_started,observed=host.utc_now())
            log_raw, log_seal = evidence.read_pjsr_log()
            log_binding = pre["binding"]["receiptBinding"]
            log_proof = verify_log(log_raw, log_seal, log_binding, receipt, observer["transcript"])

            def verify_transcript():
                need(evidence.read_pjsr_log() == (log_raw, log_seal), "N11B_PJSR_LOG_CHANGED")

            window = evidence.snapshot()
            need(all(window.get(key)==identity[key] for key in ("pid","creationFiletime")) and
                 window.get("session")==session,"N11B_SEQUENCE_WINDOW_OWNER")
            binding = dict(reservation=expected["reservation"],entrySha256=catalog["entrySha256"],
                           receiptSha256=receipt_pin)
            proof,text,image=observer["evidence"](identity=window,snapshot=evidence.snapshot,
                    read_text=evidence.read_console,capture=evidence.capture,receipt_raw=receipt,binding=binding)
            pre_pin=ref["sha"](ref["canonical"](pre))
            verify_transcript()
            proof["pjsrLog"] = log_proof
            host.persist_capture(pre_pin,proof,text,image,receipt,log_raw,log_seal)
            verify_running()
            observer["before_close"](proof,snapshot=evidence.snapshot,read_text=evidence.read_console,
                                      receipt_raw=evidence.read_receipt())
            need(host.close_permitted(expected,pre_pin,proof) is True,"N11B_SEQUENCE_CLOSE_AUTHORITY")
            verify_running()
            observer["before_close"](proof,snapshot=evidence.snapshot,read_text=evidence.read_console,
                                      receipt_raw=evidence.read_receipt())
            verify_transcript()
            evidence.close_original_once()
            exit_facts=process.wait_original_exit()
            verify_records()
            terminal=evidence.read_receipt()
            closed=adapter["after_exit"](context,pre,pre_pin,baseline,exit_facts,terminal,stage_raw)
            verify_transcript()
            closed["pjsrLog"] = log_proof
            host.persist_terminal(closed)
            verify_records()
            return closed