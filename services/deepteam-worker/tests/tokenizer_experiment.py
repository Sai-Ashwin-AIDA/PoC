"""Explicit approved experiment only: six pinned data assets, no weights/code.

Not imported by production. Download is only performed by the explicit command.
All outputs live under the approved session temporary experiment directory.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile
import email

WHEELS = {
    "tokenizers-0.22.2-cp39-abi3-win_amd64.whl":"c9ea31edff2968b44a88f97d784c2f16dc0729b8b143ed004699ebca91f05c48",
    "huggingface_hub-0.36.0-py3-none-any.whl":"7bcc9ad17d5b3f07b57c78e79d527102d08313caa278a641993acddcb894548d",
    "hf_xet-1.2.0-cp37-abi3-win_amd64.whl":"e6584a52253f72c9f52f9e549d5895ca7a471608495c4ecaa6cc73dba2b24d69",
    "filelock-4.2.2-py3-none-any.whl":"1851d2f14ca2901e98069d68333b33ad7409f56904e17b48cc0c32a0db8ed73a",
    "fsspec-2026.6.0-py3-none-any.whl":"02e0b71817df9b2169dc30a16832045764def1191b43dcff5bb85bdee212d2a1",
}
ASSETS = {
    "qwen":("Qwen/Qwen3.8-27B","37561816e66b5b9153b1b64c10968c18c1e6f4a0",{
        "tokenizer.json":(12809320,"sha256","0997f410c57a1f4e53b09e4be8f4a172d90edd9564368fb0847030937229b9f3"),
        "tokenizer_config.json":(9984,"git-sha1","35b5ec3afea617e41060511a1e5b49946e0a2a76"),
        "chat_template.jinja":(9004,"git-sha1","9bd39df8984ba783a0b32cf2ebcd2117136e79ff")}),
    "nemotron":("nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16",
        "fb0ee0bc6b3f70342afd8d84cb80dbadbaa8a1fe",{
        "tokenizer.json":(17077366,"sha256","d0432ad8b1c2984a2e2dca82e1933e3fd5628df6e95c51fba4c3ee9950dce299"),
        "tokenizer_config.json":(619,"git-sha1","7ba490ca61e32559b802be4f7b3ad2ae5132c54a"),
        "chat_template.jinja":(12927,"git-sha1","4ff5d8f17312a12dacef8ef522c9635c0f308835")}),
}


def verify(raw,size,algorithm,expected):
    actual = hashlib.sha256(raw).hexdigest() if algorithm=="sha256" else hashlib.sha1(
        b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
    if len(raw)!=size or actual!=expected:
        raise ValueError("Pinned public asset integrity mismatch.")
    return hashlib.sha256(raw).hexdigest()


def download(root):
    import httpx
    workspace = Path(__file__).resolve().parents[3]
    sys.path.insert(0,str(workspace/"apps/api/src"))
    from secmate_api.target_connection import scoped_transport_logging
    hashes = {}
    for filename,expected in WHEELS.items():
        raw = (root/"wheelhouse"/filename).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected:
            raise ValueError("Pinned experimental wheel mismatch.")
    with scoped_transport_logging(), httpx.Client(trust_env=False,follow_redirects=True,
                                                   max_redirects=5,timeout=60) as client:
        for label,(repo,revision,files) in ASSETS.items():
            directory = root/"assets"/label
            directory.mkdir(parents=True,exist_ok=True)
            hashes[label] = dict(repository=repo,revision=revision,files={})
            for filename,(size,algorithm,expected) in files.items():
                destination = directory/filename
                if destination.exists():
                    raw = destination.read_bytes()
                else:
                    with client.stream("GET",f"https://huggingface.co/{repo}/resolve/{revision}/{filename}") as response:
                        response.raise_for_status()
                        content = bytearray()
                        for chunk in response.iter_bytes():
                            if len(content)+len(chunk)>size:
                                raise ValueError("Public asset exceeded its pinned bound.")
                            content.extend(chunk)
                    raw = bytes(content)
                    verify(raw,size,algorithm,expected)
                    with destination.open("xb") as stream:
                        stream.write(raw)
                sha = verify(raw,size,algorithm,expected)
                hashes[label]["files"][filename] = dict(size=size,sha256=sha)
                print(label,filename,"verified",sha)
    manifest = root/"assets"/"experimental-manifest.json"
    raw = json.dumps(hashes,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
    if manifest.exists() and manifest.read_bytes()!=raw:
        raise ValueError("Existing experiment manifest differs.")
    if not manifest.exists():
        manifest.write_bytes(raw)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--cache-support",action="store_true")
    args = parser.parse_args()
    allowed = Path(os.environ["LOCALAPPDATA"])/"Temp/opencode/secmate-tokenizer-experiment"
    if args.root.resolve()!=allowed.resolve():
        raise SystemExit("Only the approved experiment directory is supported.")
    try:
        if args.cache_support:
            cached_support(args.root)
        else:
            download(args.root)
    except Exception:
        raise SystemExit("Approved tokenizer acquisition failed; no substitution or overwrite performed.") from None


def cached_support(root):
    wanted = {"requests":"2.34.2","tqdm":"4.70.1","jinja2":"3.1.6","markupsafe":"3.0.4",
              "packaging":"26.4","pyyaml":"6.0.4","typing-extensions":"4.16.0",
              "charset-normalizer":"3.5.3","idna":"3.20","urllib3":"2.8.0",
              "certifi":"2026.11.20","colorama":"0.4.6"}
    cache = Path(os.environ["LOCALAPPDATA"])/"pip/Cache"
    copied = set()
    for path in cache.rglob("*.body"):
        if not zipfile.is_zipfile(path):
            continue
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if not name.endswith(".dist-info/METADATA"):
                    continue
                metadata = email.message_from_bytes(archive.read(name))
                package = metadata.get("Name","").lower().replace("_","-")
                version = metadata.get("Version")
                if wanted.get(package)!=version:
                    continue
                wheel = email.message_from_bytes(archive.read(name.rsplit("/",1)[0]+"/WHEEL"))
                tag = next((tag for tag in wheel.get_all("Tag",[]) if tag=="py3-none-any"
                    or tag.endswith("-win_amd64") and tag.startswith(("cp311-","cp314-","cp39-abi3","cp37-abi3"))),None)
                if tag is None:
                    continue
                filename = package.replace("-","_")+"-"+version+"-"+tag+".whl"
                destination = root/"wheelhouse"/filename
                raw = path.read_bytes()
                if destination.exists() and destination.read_bytes()!=raw:
                    raise ValueError("Cached support wheel conflict.")
                if not destination.exists():
                    destination.write_bytes(raw)
                copied.add(filename)
    print("Exact cached support wheels:",*sorted(copied),sep="\n")


if __name__=="__main__":
    main()
