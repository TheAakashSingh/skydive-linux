"""Command-line interface."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from . import __version__
from .desktop import desktop_info,open_url
from .repo_scan import scan_repository
from .intelligence import analyze_project
from .ollama import generate,OllamaError
from .api import serve as serve_api

def build_parser() -> argparse.ArgumentParser:
    parser=argparse.ArgumentParser(prog="skydive",description="Local-first Linux agent and repository intelligence toolkit")
    parser.add_argument("--version",action="version",version=f"skydive {__version__}")
    sub=parser.add_subparsers(dest="command",required=True)
    doctor=sub.add_parser("doctor",help="Show Linux desktop/session diagnostics"); doctor.set_defaults(func=lambda a:desktop_info())
    scan=sub.add_parser("inspect",help="Create a read-only repository inventory and risk report")
    scan.add_argument("path",type=Path); scan.add_argument("--out",type=Path); scan.add_argument("--max-file-bytes",type=int,default=1_000_000)
    scan.set_defaults(func=lambda a:scan_repository(a.path,a.max_file_bytes))
    intel=sub.add_parser("analyze",help="Analyze source files, symbols and dependency references")
    intel.add_argument("path",type=Path); intel.add_argument("--out",type=Path); intel.add_argument("--max-files",type=int,default=5000)
    intel.set_defaults(func=lambda a:analyze_project(a.path,a.max_files))
    open_cmd=sub.add_parser("open-url",help="Open an HTTP(S) URL after explicit confirmation")
    open_cmd.add_argument("url"); open_cmd.add_argument("--confirm",action="store_true")
    open_cmd.set_defaults(func=lambda a:{"opened":open_url(a.url,a.confirm)})
    ask=sub.add_parser("ask",help="Ask a local Ollama model (localhost only; no cloud fallback)")
    ask.add_argument("prompt"); ask.add_argument("--model",default="qwen2.5:3b"); ask.add_argument("--host",default="http://127.0.0.1:11434")
    ask.set_defaults(func=lambda a:{"model":a.model,"response":generate(a.prompt,a.model,a.host)})
    server=sub.add_parser("serve",help="Start the loopback-only local agent API")
    server.add_argument("--host",default="127.0.0.1")
    server.add_argument("--port",type=int,default=8765)
    server.add_argument("--audit-log",default="~/.local/state/skydive/audit.jsonl")
    server.add_argument("--task-db",default="~/.local/state/skydive/tasks.sqlite3")
    server.add_argument("--model",default="qwen2.5:3b")
    server.add_argument("--ollama-url",default="http://127.0.0.1:11434")
    server.add_argument("--workspace",action="append",default=[],help="Allowed workspace root (repeatable)")
    server.set_defaults(func=lambda a:serve_api(a.host,a.port,a.audit_log,a.workspace,a.task_db,a.model,a.ollama_url))
    return parser

def main() -> None:
    args=build_parser().parse_args()
    try:
        result=args.func(args)
        if result is not None:
            rendered=json.dumps(result,indent=2,ensure_ascii=False)+"\n"
            if getattr(args,"out",None):
                args.out.expanduser().write_text(rendered,encoding="utf-8"); print(f"Report written to {args.out}")
            else: sys.stdout.write(rendered)
    except (OSError,ValueError,PermissionError,OllamaError) as exc:
        print(f"error: {exc}",file=sys.stderr); raise SystemExit(2) from exc

if __name__=="__main__": main()
