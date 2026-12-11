from uuid import uuid4

import pytest

from secmate_api.local_agent_owner_review import OwnerReviews
from secmate_api.local_agent_store import LocalStoreError


def binding():
    return dict(registration_id=str(uuid4()), connection_revision=1, agent_id=str(uuid4()),
                manifest_sha256="a"*64, spec_sha256="b"*64, policy_sha256="c"*64,
                configuration_sha256="d"*64)


def test_latest_review_revocation_and_all_bindings(tmp_path):
    reviews = OwnerReviews(tmp_path)
    reviews.store.initialize()
    value = binding()
    assert reviews.status(value) == "NOT_REVIEWED"
    reviews.append(value, "APPROVE")
    assert reviews.status(value) == "APPROVED"
    for key in ("manifest_sha256", "spec_sha256", "policy_sha256", "configuration_sha256"):
        assert reviews.status(value | {key:"e"*64}) == "STALE"
    assert reviews.status(value | {"connection_revision":2}) == "STALE"
    reviews.append(value, "REVOKE")
    assert reviews.status(value) == "STALE"
    with pytest.raises(LocalStoreError):
        with reviews.store.connection(write=True) as connection:
            connection.execute("DELETE FROM review_events")
    assert reviews.status(value) == "STALE"


def test_missing_state_is_not_unreviewed(tmp_path):
    with pytest.raises(LocalStoreError):
        OwnerReviews(tmp_path).status(binding())
