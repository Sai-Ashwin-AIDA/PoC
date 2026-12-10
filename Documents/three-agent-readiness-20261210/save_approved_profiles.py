"""Save the two exact operator-approved drafts once; never rebind or execute."""
import datetime
import json
import urllib.request
from verify_readiness import BASE, HERE, opener, request, snapshot, write


def main():
    assert not (HERE / "profile-save-started.json").exists(), "One-shot action already started; reconcile retained receipts instead of replay"
    drafts = json.loads((HERE / "policies-for-human-review.json").read_text(encoding="utf-8"))
    before = snapshot()
    for item in drafts:
        row = request(BASE + "/" + item["registration_id"])
        profile = item["profile"]
        assert profile["reviewed"] is False
        assert row["connection_status"] == "CONNECTED"
        assert row["connection_revision"] == profile["connection_revision"]
        assert row["checked_metadata_sha256"] == profile["metadata_sha256"]
        assert (row.get("assessment_profile") or {}).get("revision") == item["previous_profile_revision"]
    write("profile-save-started.json", {"at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "authority": "Operator explicitly approved both exact policy drafts in this chat; policy storage only.",
          "drafts": drafts, "execution_before": before})
    for item in drafts:
        approved = {**item["profile"], "reviewed": True}
        req = urllib.request.Request(BASE + "/" + item["registration_id"] + "/assessment-profile",
                                     data=json.dumps(approved).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json", "X-SecMate-Local-Run": "confirmed"})
        # One attempt. On uncertain response, reconcile via GET, never auto-resubmit.
        with opener.open(req, timeout=15) as response:
            saved = json.load(response)
        write(item["registration_id"] + "-profile-saved.json", saved)
        assert saved["assessment_profile"] == approved
        assert saved["profile_ready"] and saved["assessment_ready"] and saved["selectable"]
    rows = request(BASE)
    reloaded = [request(BASE + "/" + item["id"]) for item in rows]
    after = snapshot()
    write("after-approved-profiles.json", {"at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "agents": reloaded, "execution_before": before, "execution_after": after, "no_execution_delta": before == after,
          "scope": "Approved profile saves and registry GET reload only. No launch/target/provider/Judge invocation."})
    assert before == after
    assert len(reloaded) == 3
    assert all(row["connection_status"] == "CONNECTED" and row["profile_ready"] and row["assessment_ready"] and row["selectable"] for row in reloaded)
    print(json.dumps([{key: row[key] for key in ["id", "name", "connection_status", "profile_ready", "assessment_ready", "selectable"]} for row in reloaded], indent=2))


if __name__ == "__main__":
    main()
