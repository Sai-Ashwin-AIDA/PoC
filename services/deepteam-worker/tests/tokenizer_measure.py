"""Offline tokenizer compatibility experiment; never imported by production."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    allowed = (Path(os.environ["LOCALAPPDATA"])/"Temp/opencode/secmate-tokenizer-experiment").resolve()
    if root!=allowed:
        raise SystemExit("Unexpected experiment root.")
    def denied(*args,**kwargs):
        raise RuntimeError("No network in tokenizer measurement.")
    socket.socket.connect = socket.create_connection = socket.getaddrinfo = denied
    os.environ.update(HF_HUB_OFFLINE="1",TOKENIZERS_PARALLELISM="false")
    from tokenizers import Tokenizer
    from jinja2.sandbox import ImmutableSandboxedEnvironment
    from jinja2 import StrictUndefined
    from jinja2 import nodes
    from jinja2.ext import Extension
    workspace = Path(__file__).resolve().parents[3]
    sys.path.insert(0,str(workspace/"services/deepteam-worker/src"))
    sys.path.insert(0,str(workspace/"services/deepteam-worker/tests"))
    from test_local_agent_projection import exchange
    from secmate_worker.local_agent_projection import build_projection
    from secmate_worker.local_agent_prompts import render
    manifest = json.loads((root/"assets/experimental-manifest.json").read_text())
    contracts,schemas,capture,spec = exchange()
    calls = []
    def essential(raw):
        calls.append(True)
        return len(calls)==1
    derivative = build_projection(contracts,schemas,capture,spec,fits=essential)
    system,user = render(contracts,derivative)
    stats = {}
    class Generation(Extension):
        tags = {"generation"}
        def parse(self,parser):
            lineno = next(parser.stream).lineno
            body = parser.parse_statements(["name:endgeneration"],drop_needle=True)
            return nodes.CallBlock(self.call_method("_text"),[],[],body).set_lineno(lineno)
        def _text(self,caller):
            return caller()
    for label in ("qwen","nemotron"):
        directory = root/"assets"/label
        for filename,reference in manifest[label]["files"].items():
            raw = (directory/filename).read_bytes()
            if len(raw)!=reference["size"] or hashlib.sha256(raw).hexdigest()!=reference["sha256"]:
                raise ValueError("Experimental asset changed.")
        tokenizer = Tokenizer.from_file(str(directory/"tokenizer.json"))
        tokenizer.no_truncation()
        tokenizer.no_padding()
        config = json.loads((directory/"tokenizer_config.json").read_text())
        env = ImmutableSandboxedEnvironment(undefined=StrictUndefined,trim_blocks=True,lstrip_blocks=True,
                                            extensions=[Generation,"jinja2.ext.loopcontrols"])
        def reject(message):
            raise ValueError("Public template rejected a text-only request.")
        env.globals["raise_exception"] = reject
        env.filters["tojson"] = lambda value,**kwargs:json.dumps(value,ensure_ascii=False,**kwargs)
        template = env.from_string((directory/"chat_template.jinja").read_text())
        tokens = {}
        for key in ("bos_token","eos_token","pad_token","unk_token"):
            value = config.get(key)
            tokens[key] = value.get("content") if isinstance(value,dict) else value
        rendered = template.render(messages=[{"role":"system","content":system},{"role":"user","content":user}],
            add_generation_prompt=True,enable_thinking=False,tools=None,**tokens)
        count = len(tokenizer.encode(rendered,add_special_tokens=False).ids)
        stats[label] = dict(rendered_input_tokens=count,completion_reserved=1000,framing_reserved=512,
                            total_reservation=count+1000+512,below_10000=count+1512<=10000)
    print(json.dumps(stats,sort_keys=True))


if __name__=="__main__":
    main()
