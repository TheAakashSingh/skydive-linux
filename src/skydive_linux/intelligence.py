"""Lightweight, read-only source intelligence for Python and JavaScript projects."""
from __future__ import annotations
import ast
from pathlib import Path
from typing import Any

SKIP={".git",".venv","venv","node_modules","dist","build","__pycache__"}

def _inside_root(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=True).relative_to(root)
        return True
    except (OSError, ValueError):
        return False

def analyze_project(root: str | Path, max_files: int = 5000) -> dict[str, Any]:
    if not isinstance(max_files, int) or isinstance(max_files, bool) or not 1 <= max_files <= 20_000:
        raise ValueError("max_files must be an integer between 1 and 20000")
    try:
        base=Path(root).expanduser().resolve(strict=True)
    except FileNotFoundError as exc:
        raise NotADirectoryError(str(root)) from exc
    if not base.is_dir():
        raise NotADirectoryError(str(base))
    files=[]; imports: dict[str,int]={}; symbols=[]; errors=[]; count=0
    for path in sorted(base.rglob("*")):
        if not _inside_root(path, base) or not path.is_file():
            continue
        if any(p in SKIP for p in path.relative_to(base).parts):
            continue
        if path.suffix.lower() not in {".py",".js",".jsx",".ts",".tsx"}:
            continue
        count+=1
        if count>max_files:
            errors.append(f"File limit reached ({max_files}); remaining files skipped.")
            break
        rel=path.relative_to(base).as_posix()
        try: source=path.read_text(encoding="utf-8")
        except (OSError,UnicodeDecodeError): continue
        entry={"path":rel,"language":"python" if path.suffix==".py" else "javascript"}
        if path.suffix==".py":
            try:
                tree=ast.parse(source,filename=rel)
                for node in ast.walk(tree):
                    if isinstance(node,ast.Import):
                        for alias in node.names: imports[alias.name.split(".")[0]]=imports.get(alias.name.split(".")[0],0)+1
                    elif isinstance(node,ast.ImportFrom) and node.module:
                        name=node.module.split(".")[0]; imports[name]=imports.get(name,0)+1
                    elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                        symbols.append({"path":rel,"kind":"class" if isinstance(node,ast.ClassDef) else "function","name":node.name,"line":node.lineno})
                entry["parse"]="ok"
            except SyntaxError as exc:
                entry["parse"]="error"; errors.append(f"{rel}:{exc.lineno}: {exc.msg}")
        else:
            entry["parse"]="heuristic"
            for line in source.splitlines():
                stripped=line.strip()
                if stripped.startswith(("import ","export ")):
                    mod=stripped[:180]
                    imports[mod]=imports.get(mod,0)+1
        files.append(entry)
    return {"schema_version":1,"root":str(base),"summary":{"source_files":len(files),"python_symbols":len(symbols),"dependency_references":len(imports)},"files":files,"symbols":symbols,"dependency_references":[{"name":k,"references":v} for k,v in sorted(imports.items(),key=lambda x:(-x[1],x[0]))],"errors":errors,"limitations":["Python syntax is parsed with the standard library AST.","JavaScript/TypeScript analysis is heuristic, not a full parser.","Symlinks escaping the workspace root are excluded.","This is source inventory, not a full semantic or vulnerability audit."]}
