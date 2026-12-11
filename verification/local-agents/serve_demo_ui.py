"""Loopback-only reviewed static SPA + fixed local API proxy; no npm/Vite server."""
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import time
from urllib.parse import unquote,urlsplit

import httpx
from secmate_api import jobs

REPO=Path(__file__).resolve().parents[2]
DIST=REPO/"apps/web/dist"
SESSION=REPO/"verification/local-agents/harbor-demo-20261130/session-02"
ALLOWED_HOSTS={"127.0.0.1:5173","localhost:5173"}
ALLOWED_ORIGINS={"http://127.0.0.1:5173","http://localhost:5173"}


class Handler(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.0"

    def log_message(self,*args):
        pass  # Never log request paths, bodies, headers or credentials.

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def reply(self,status,raw,content_type,headers=None):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        for key,value in (headers or {}).items():
            self.send_header(key,value)
        self.end_headers()
        if self.command!="HEAD":
            self.wfile.write(raw)

    def do_HEAD(self):
        self.handle_request()

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def handle_request(self):
        try:
            if self.headers.get("Host") not in ALLOWED_HOSTS:
                return self.reply(403,b"Untrusted host.","text/plain")
            if self.headers.get("Origin") not in {None,*ALLOWED_ORIGINS}:
                return self.reply(403,b"Untrusted origin.","text/plain")
            if len(self.path)>2048 or self.headers.get("Transfer-Encoding"):
                return self.reply(400,b"Invalid request.","text/plain")
            size=int(self.headers.get("Content-Length","0"))
            if not 0<=size<=16384 or self.command in {"GET","HEAD"} and size:
                return self.reply(413,b"Request body rejected.","text/plain")
            parts=urlsplit(self.path)
            if parts.scheme or parts.netloc or parts.fragment:
                return self.reply(400,b"Invalid request target.","text/plain")
            if parts.path.startswith("/api/"):
                if not parts.path.startswith("/api/v1/"):
                    return self.reply(404,b"Not found.","text/plain")
                body=self.rfile.read(size) if size else b""
                headers={name:self.headers[name] for name in (
                    "Content-Type","Origin","X-SecMate-Local-Run","Idempotency-Key")
                    if self.headers.get(name) is not None}
                headers["Accept"]="application/json"
                headers["Accept-Encoding"]="identity"
                # No supplied target/Host/Authorization forwarding and no redirect:
                # this can reach only the verified local API, never a provider.
                with httpx.Client(trust_env=False,follow_redirects=False,timeout=15) as client:
                    with client.stream(self.command,"http://127.0.0.1:8000"+self.path,
                                       headers=headers,content=body) as upstream:
                        raw=bytearray()
                        for chunk in upstream.iter_raw():
                            if len(raw)+len(chunk)>4*1024*1024:
                                raise ValueError()
                            raw.extend(chunk)
                        if upstream.headers.get("content-encoding","identity")!="identity":
                            raise ValueError()
                        return self.reply(upstream.status_code,bytes(raw),
                            upstream.headers.get("content-type","application/json"))
            if self.command not in {"GET","HEAD"}:
                return self.reply(405,b"Static resources are read-only.","text/plain")
            path=(DIST/unquote(parts.path).lstrip("/")).resolve()
            if not path.is_relative_to(DIST.resolve()) or path.is_symlink():
                return self.reply(403,b"Path rejected.","text/plain")
            if path.is_dir():
                path=path/"index.html"
            if not path.is_file():
                if path.suffix or "text/html" not in self.headers.get("Accept",""):
                    return self.reply(404,b"Not found.","text/plain")
                path=DIST/"index.html"  # SPA route fallback, not API fallback.
            expected=self.server.build_hashes.get(path.relative_to(DIST).as_posix())
            raw=path.read_bytes()
            if not expected or hashlib.sha256(raw).hexdigest()!=expected:
                raise ValueError()
            kind=mimetypes.guess_type(str(path))[0] or "application/octet-stream"
            return self.reply(200,raw,kind)
        except (Exception,):
            try:
                self.reply(502,b"Local UI/API operation unavailable; no retry performed.","text/plain")
            except (OSError,ValueError):
                pass


class Server(ThreadingHTTPServer):
    daemon_threads=True
    def handle_error(self,*args):
        pass


if __name__=="__main__":
    assert (DIST/"index.html").is_file()
    paths=[p for p in DIST.rglob("*") if p.is_file()]
    assert not any(p.is_symlink() or getattr(p.lstat(),"st_file_attributes",0)&0x400
                   for p in [DIST,*DIST.rglob("*")])
    hashes={p.relative_to(DIST).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    api=json.loads((SESSION/"api-process-dispatch-fixed.json").read_bytes())
    assert jobs.process_identity(api["pid"])==api["creation_identity"]
    server=Server(("127.0.0.1",5173),Handler)
    server.build_hashes=hashes
    import os
    receipt=dict(kind="PYTHON_STATIC_DEMO_UI_FIXED_LOCAL_API_PROXY",pid=os.getpid(),
        creation_identity=jobs.process_identity(os.getpid()),listen="127.0.0.1:5173",
        upstream="http://127.0.0.1:8000",build_files=hashes,started_unix=time.time(),
        restrictions="No npm dev/preview server; fixed upstream; trusted Host/Origin; bounded bodies; no access logging.")
    with (SESSION/"static-ui-process.json").open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print("Reviewed static UI: http://127.0.0.1:5173 (fixed local API proxy; no inference triggered).",flush=True)
    server.serve_forever()
