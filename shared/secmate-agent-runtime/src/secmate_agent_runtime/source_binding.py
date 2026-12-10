"""Local implementation fingerprint for frozen new-protocol worker admissions."""
from hashlib import sha256
from pathlib import Path


def source_digest():
    root = Path(__file__).resolve().parent
    names = ("__init__.py", "contracts.py", "profile.py", "source_binding.py")
    value = sha256()
    for name in names:
        value.update(name.encode("ascii") + b"\x00" + (root / name).read_bytes() + b"\x00")
    return value.hexdigest()
