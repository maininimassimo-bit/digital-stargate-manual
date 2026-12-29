"""Private Owner publication and separate read-only worker handoff. No HTTP route."""
import datetime as dt

from tools.pixinsight.local_pilot.transport_http import google_owner
from .origin_inspection import fields, require, opaque, digest
from .origin_redemption import _validated_permit, redemption_provider
from .origin_storage import _create, _verify


def _key(pin):
    return 's1-development-approved/v1/' + pin


def publish_approval(approvals, permit_bytes, decision, token, *, client_id, owner_email,
                     owner_ref, permit_pin, history_pin, approvals_name, journal_name):
    """Only decision and token come from the Owner. Pin all other inputs independently."""
    require(type(token) is str and 0 < len(token) <= 8192
            and type(client_id) is str and client_id.strip()
            and type(owner_email) is str and owner_email.strip()
            and opaque(owner_ref), 'OWNER_CONFIG')
    google_owner(token, client_id, owner_email)
    fields(decision, {'action', 'permitSha256'})
    require(decision == dict(action='APPROVE_S1_DEVELOPMENT_ORIGIN', permitSha256=permit_pin),
            'OWNER_DECISION')
    permit, start, end = _validated_permit(journal_name, permit_bytes, permit_pin)
    require(approvals.name == approvals_name and approvals_name != journal_name
            and permit['ownerRef'] == owner_ref and permit['historySha256'] == history_pin,
            'OWNER_BINDING')
    now = dt.datetime.now(dt.timezone.utc)
    require(start <= now < end, 'OWNER_WINDOW')
    version = _create(approvals, _key(permit_pin), permit_bytes)
    require(now <= dt.datetime.now(dt.timezone.utc) < end, 'OWNER_WINDOW')
    return dict(permitSha256=permit_pin, generation=version)


def approved_provider(approvals, journal, permit_bytes, *, approvals_name, permit_pin,
                      generation, history_pin):
    """Use a read-only approval handle. A worker cannot publish its own approval."""
    require(digest(permit_pin) and approvals.name == approvals_name
            and approvals_name != journal.name and type(generation) is int
            and generation > 0, 'APPROVAL_CONFIG')
    permit, _, _ = _validated_permit(journal.name, permit_bytes, permit_pin)
    require(permit['historySha256'] == history_pin, 'APPROVAL_HISTORY')
    redeem = redemption_provider(journal, permit_bytes, trusted_sha256=permit_pin)

    def consume(*args):
        require(approvals.name == approvals_name, 'APPROVAL_STORE')
        _verify(approvals, _key(permit_pin), generation, permit_bytes)
        return redeem(*args)

    return consume
