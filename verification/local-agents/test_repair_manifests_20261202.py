"""Narrow helper-only tests; fictional temporary ZIPs, no services or real stores."""

import argparse
import base64
import csv
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location(
    "repair_manifests", Path(__file__).with_name("repair_manifests_20261202.py"))
repair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repair)
TEMP = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"


class RepairHelpers(unittest.TestCase):
    def test_build_requires_explicit_source_settled_signal(self):
        with self.assertRaisesRegex(ValueError, "source-settled"):
            repair.build(argparse.Namespace(source_settled=False))

    def test_receipts_are_exclusive_create(self):
        with tempfile.TemporaryDirectory(dir=TEMP, prefix="repair-helper-") as root:
            path = Path(root) / "receipt.json"
            repair.save(path, {"historical": True})
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                repair.save(path, {"historical": False})
            self.assertEqual(before, path.read_bytes())

    def test_explicit_blueprint_hash_cannot_be_omitted_or_malformed(self):
        for invalid in ("", "later", "A" * 64):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                repair.design(invalid)

    def fictional_wheel(self, root, *, altered_source=False, bad_record=False, extra=False):
        source = root / "local-agent-adapter/src/secmate_local_agent_adapter/__init__.py"
        source.parent.mkdir(parents=True)
        source.write_bytes(b'"""Fictional producer."""\n')
        sources = {source.relative_to(root).as_posix(): repair.sha(source)}
        files = {
            "secmate_local_agent_adapter/__init__.py": (
                b"different\n" if altered_source else source.read_bytes()),
            "secmate_local_agent_adapter-0.1.0.dist-info/METADATA":
                b"Metadata-Version: 2.4\nName: secmate-local-agent-adapter\nVersion: 0.1.0\n",
        }
        if extra:
            files["secmate_local_agent_adapter/unreviewed.py"] = b"pass\n"
        rows = []
        for name, raw in files.items():
            digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=").decode()
            rows.append((name, "sha256=" + ("wrong" if bad_record else digest), str(len(raw))))
        record = "secmate_local_agent_adapter-0.1.0.dist-info/RECORD"
        rows.append((record, "", ""))
        stream = io.StringIO()
        csv.writer(stream).writerows(rows)
        files[record] = stream.getvalue().encode()
        wheel = root / "fictional.whl"
        with zipfile.ZipFile(wheel, "w") as archive:
            for name, raw in files.items():
                archive.writestr(name, raw)
        return wheel, sources

    def test_zip_source_equality_and_record_integrity(self):
        for options, expected in (
            ({}, None), ({"altered_source": True}, "Wheel/source mismatch"),
            ({"bad_record": True}, "Invalid wheel RECORD"),
            ({"extra": True}, "Unexpected or missing"),
        ):
            with self.subTest(options=options), tempfile.TemporaryDirectory(
                    dir=TEMP, prefix="repair-helper-") as directory:
                root = Path(directory)
                wheel, sources = self.fictional_wheel(root, **options)
                with patch.object(repair, "ROOT", root):
                    if expected:
                        with self.assertRaisesRegex(ValueError, expected):
                            repair.verify_wheel(wheel, sources)
                    else:
                        repair.verify_wheel(wheel, sources)

    def test_installed_metadata_and_source_must_match(self):
        with tempfile.TemporaryDirectory(dir=TEMP, prefix="repair-helper-") as directory:
            root = Path(directory)
            wheel, sources = self.fictional_wheel(root)
            site = root / "site-packages"
            with zipfile.ZipFile(wheel) as archive:
                archive.extractall(site)
            value = {"wheel_path": wheel.name, "wheel_sha256": repair.sha(wheel)}
            with patch.object(repair, "ROOT", root), \
                    patch.object(repair, "reviewed_build", return_value=value):
                result = repair.installed_payload(site, "fictional-reviewed-hash")
                self.assertEqual(len(result["installed_payload_members"]), 2)
                (site / "secmate_local_agent_adapter-0.1.0.dist-info/METADATA").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "Installed wheel payload differs"):
                    repair.installed_payload(site, "fictional-reviewed-hash")


if __name__ == "__main__":
    unittest.main()
