"""Command-line interface."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from . import __version__
from .desktop import desktop_info,open_url
from .desktop_runtime.accessibility import observe_accessibility
from .browser.controller import BrowserController,BrowserPolicy
from .repo_scan import scan_repository
from .intelligence import analyze_project
from .ollama import generate
from .api import serve as serve_api
from .config.settings import load_settings

def _observe_desktop(args):
    if not args.confirm: raise PermissionError("Desktop accessibility observation requires --confirm")
    return observe_accessibility(max_depth=args.max_depth,max_nodes=args.max_nodes)

def _browser_open(args):
    if not args.confirm: raise PermissionError("Browser navigation requires --confirm")
    policy=BrowserPolicy(tuple(args.allow_domain),allow_localhost=args.allow_localhost)
    with BrowserController(policy,headless=not args.headed) as browser:
        opened=browser.open(args.url,confirmed=True)
        return {"page":opened,"snapshot":browser.snapshot()}

def _serve(args):
    settings=load_settings(args.config)
    return serve_api(
        args.host or settings.api_host,
        args.port or settings.api_port,
        args.audit_log or settings.audit_path,
        args.workspace if args.workspace else list(settings.workspace_roots),
        args.task_db or settings.task_db,
        args.model or settings.model_name,
        args.ollama_url or settings.ollama_url,
    )

def build_parser()->argparse.ArgumentParser:
    parser=argparse.ArgumentParser(prog="skydive",description="Local-first Linux agent and repository intelligence toolkit")
    parser.add_argument("--version",action="version",version=f"skydive {__version__}")
    sub=parser.add_subparsers(dest="command",required=True)
    doctor=sub.add_parser("doctor",help="Show Linux desktop/session diagnostics");doctor.set_defaults(func=lambda a:desktop_info())
    scan=sub.add_parser("inspect",help="Create a read-only repository inventory and risk report")
    scan.add_argument("path",type=Path);scan.add_argument("--out",type=Path);scan.add_argument("--max-file-bytes",type=int,default=1_000_000)
    scan.set_defaults(func=lambda a:scan_repository(a.path,a.max_file_bytes))
    intel=sub.add_parser("analyze",help="Analyze source files, symbols and dependency references")
    intel.add_argument("path",type=Path);intel.add_argument("--out",type=Path);intel.add_argument("--max-files",type=int,default=5000)
    intel.set_defaults(func=lambda a:analyze_project(a.path,a.max_files))
    open_cmd=sub.add_parser("open-url",help="Open an HTTP(S) URL after explicit confirmation")
    open_cmd.add_argument("url");open_cmd.add_argument("--confirm",action="store_true")
    open_cmd.set_defaults(func=lambda a:{"opened":open_url(a.url,a.confirm)})
    observe=sub.add_parser("observe-desktop",help="Read a bounded AT-SPI accessibility tree")
    observe.add_argument("--confirm",action="store_true");observe.add_argument("--max-depth",type=int,default=6);observe.add_argument("--max-nodes",type=int,default=300)
    observe.set_defaults(func=_observe_desktop)
    browser=sub.add_parser("browser-open",help="Open an allowlisted page and return a bounded text snapshot")
    browser.add_argument("url");browser.add_argument("--allow-domain",action="append",default=[],required=True)
    browser.add_argument("--allow-localhost",action="store_true");browser.add_argument("--headed",action="store_true")
    browser.add_argument("--confirm",action="store_true");browser.set_defaults(func=_browser_open)
    ask=sub.add_parser("ask",help="Ask a local Ollama model (localhost only; no cloud fallback)")
    ask.add_argument("prompt");ask.add_argument("--model",default="qwen2.5:3b");ask.add_argument("--host",default="http://127.0.0.1:11434")
    ask.set_defaults(func=lambda a:{"model":a.model,"response":generate(a.prompt,a.model,a.host)})
    server=sub.add_parser("serve",help="Start the loopback-only local agent API and dashboard")
    server.add_argument("--config",default=None,help="Optional TOML configuration file");server.add_argument("--host",default=None);server.add_argument("--port",type=int,default=None)
    server.add_argument("--audit-log",default=None)
    server.add_argument("--task-db",default=None)
    server.add_argument("--model",default=None);server.add_argument("--ollama-url",default=None)
    server.add_argument("--workspace",action="append",default=[],help="Allowed workspace root (repeatable)")
    server.set_defaults(func=_serve)
    return parser

def main()->None:
    args=build_parser().parse_args()
    try:
        result=args.func(args)
        if result is not None:
            rendered=json.dumps(result,indent=2,ensure_ascii=False)+"\n"
            if getattr(args,"out",None):
                args.out.expanduser().write_text(rendered,encoding="utf-8");print(f"Report written to {args.out}")
            else:sys.stdout.write(rendered)
    except (OSError,ValueError,PermissionError,RuntimeError) as exc:
        print(f"error: {exc}",file=sys.stderr);raise SystemExit(2) from exc

if __name__=="__main__":main()
