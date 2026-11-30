"""Static class-to-class references inside one service for Python, Go, JavaScript/TypeScript and Ruby.

In these languages a file name usually differs from the names of the classes it declares, so each
reference is attributed to a partition member by the naming scheme of `GenericExtractor`.
"""

import ast
import os
import re
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

from fyp_cdq.extractors.java_extractor import strip_java_comments_and_strings

_JS_EXTENSIONS = (".js", ".ts", ".jsx", ".tsx", ".mjs", ".vue")
HANDLED_EXTENSIONS = (".py", ".go", ".rb") + _JS_EXTENSIONS

_SKIP_DIRS = {
    "node_modules", "vendor", "dist", "build", "target", "out", "bin", "obj", "coverage",
    "__pycache__", "venv", "docs", "doc", "test", "tests", "testing", "__tests__",
    "testdata", "e2e", "spec", "specs", "migrations", "mocks", "mock",
}
_TEST_SUFFIXES = ("_test.go", "_test.py", "_spec.rb", "_test.rb", ".pb.go", "_pb2.py", "_pb2_grpc.py",
                  ".spec.ts", ".test.ts", ".spec.js", ".test.js", ".spec.tsx", ".test.tsx", ".d.ts", ".min.js")

Edges = Set[Tuple[str, str]]


def _source_files(sdir: Path, extensions: Tuple[str, ...]) -> List[Path]:
    found = []
    for root, dirs, files in os.walk(sdir):
        dirs[:] = sorted(d for d in dirs if d.lower() not in _SKIP_DIRS and not d.startswith("."))
        for f in sorted(files):
            fl = f.lower()
            if fl.endswith(extensions) and not fl.endswith(_TEST_SUFFIXES) and not fl.startswith("test_"):
                found.append(Path(root) / f)
    return found


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _loose_code_owner(path: Path, declared: List[str]) -> str:
    """The member that code outside any class belongs to: the class named like the file, else the first."""
    stem = path.stem.replace("_", "").lower()
    return next((d for d in declared if d.split(".")[-1].lower() == stem), declared[0])


def _python_edges(sdir: Path, members: Set[str]) -> Edges:
    trees, paths = {}, {}
    for path in _source_files(sdir, (".py",)):
        module = path.relative_to(sdir).with_suffix("").as_posix().replace("/", ".")
        try:
            trees[module] = ast.parse(_read(path))
        except Exception:
            continue
        paths[module] = path

    # In a module with classes, only the classes are members, so its top-level functions get an owner.
    functions: Dict[str, str] = {}
    for module, tree in trees.items():
        declared = [f"{module}.{n.name}" for n in tree.body if isinstance(n, ast.ClassDef)]
        declared = [d for d in declared if d in members]
        if declared:
            owner = _loose_code_owner(paths[module], declared)
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions[f"{module}.{node.name}"] = owner

    def find_module(name: str):
        """Matches an import path to a module in the service, ignoring leading package names."""
        parts = name.split(".")
        for i in range(len(parts)):
            candidate = ".".join(parts[i:])
            if candidate in trees:
                return candidate
            if f"{candidate}.__init__" in trees:
                return f"{candidate}.__init__"
        return None

    edges: Edges = set()
    for module, tree in trees.items():
        modules: Dict[str, str] = {}
        symbols: Dict[str, Tuple[str, str]] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    target = find_module(alias.name)
                    if target:
                        modules[alias.asname or alias.name] = target
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    parent = module.split(".")[:-node.level]
                    base = ".".join(parent + ([base] if base else []))
                for alias in node.names:
                    local = alias.asname or alias.name
                    submodule = find_module(f"{base}.{alias.name}" if base else alias.name)
                    if submodule and submodule.split(".")[-1] == alias.name:
                        modules[local] = submodule
                    elif base and find_module(base):
                        symbols[local] = (find_module(base), alias.name)

        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        local_classes = {c.name: f"{module}.{c.name}" for c in classes}
        segments = [(local_classes[c.name], c) for c in classes] or [(module, tree)]
        segments += [
            (functions[f"{module}.{n.name}"], n) for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and f"{module}.{n.name}" in functions
        ]

        for source, segment in segments:
            if source not in members:
                continue
            for node in ast.walk(segment):
                chain = []
                while isinstance(node, ast.Attribute):
                    chain.insert(0, node.attr)
                    node = node.value
                if not isinstance(node, ast.Name):
                    continue
                chain.insert(0, node.id)
                candidates = []
                if chain[0] in local_classes:
                    candidates = [local_classes[chain[0]]]
                elif f"{module}.{chain[0]}" in functions:
                    candidates = [f"{module}.{chain[0]}"]
                elif chain[0] in symbols:
                    target, symbol = symbols[chain[0]]
                    candidates = [f"{target}.{symbol}", target]
                else:
                    for i in range(len(chain), 0, -1):
                        target = modules.get(".".join(chain[:i]))
                        if target:
                            candidates = [f"{target}.{chain[i]}"] if i < len(chain) else []
                            candidates.append(target)
                            break
                candidates = [functions.get(c, c) for c in candidates]
                target = next((c for c in candidates if c in members), None)
                if target and target != source:
                    edges.add((source, target))
    return edges


def _go_edges(sdir: Path, members: Set[str]) -> Edges:
    files = []
    functions: Dict[str, str] = {}
    for path in _source_files(sdir, (".go",)):
        code = strip_java_comments_and_strings(re.sub(r"`[^`]*`", '""', _read(path)))
        pkg_match = re.search(r"^\s*package\s+(\w+)", code, re.MULTILINE)
        if not pkg_match:
            continue
        pkg = pkg_match.group(1)
        # A file without types is itself a member; otherwise its top-level functions need an owner.
        types = re.findall(r"\btype[ \t]+(\w+)[ \t]+(?:struct|interface)\b", code)
        declared = [f"{pkg}.{t}" for t in types if f"{pkg}.{t}" in members]
        if declared:
            loose_owner = _loose_code_owner(path, declared)
        else:
            loose_owner = None if types else f"{pkg}.{path.stem}"
        chunks = re.split(r"(?m)^(?=(?:func|type|var|const|import)\b)", code)
        if loose_owner in members:
            for chunk in chunks:
                function = re.match(r"func\s+(\w+)", chunk)
                if function:
                    functions[f"{pkg}.{function.group(1)}"] = loose_owner
        files.append((pkg, chunks, loose_owner, bool(types)))

    edges: Edges = set()
    for pkg, chunks, loose_owner, has_types in files:
        for chunk in chunks:
            receiver = re.match(r"func\s*\(\s*(?:\w+\s+)?\*?\s*(\w+)", chunk)
            declared_type = re.match(r"type\s+(\w+)", chunk)
            owner = receiver or declared_type
            if owner:
                source = f"{pkg}.{owner.group(1)}"
            elif chunk.startswith("func") or (not has_types and not chunk.startswith(("package", "import"))):
                source = loose_owner
            else:
                continue
            if source not in members:
                continue
            targets = [
                f"{qualifier or pkg}.{name}"
                for qualifier, name in re.findall(r"(?:\b(\w+)\s*\.\s*)?\b([A-Za-z_]\w*)\b", chunk)
            ]
            # Calls of top-level functions. Declared names (including method names and the method
            # lists of interfaces) and method calls are not calls of a top-level function.
            body = "" if declared_type else re.sub(r"^func\s*(?:\([^)]*\)\s*)?\w+", "func", chunk)
            targets += [
                functions.get(f"{qualifier or pkg}.{name}")
                for qualifier, name in re.findall(r"(?<![\w.])(?:(\w+)\.)?([A-Za-z_]\w*)\s*\(", body)
            ]
            for target in targets:
                if target in members and target != source:
                    edges.add((source, target))
    return edges


def _js_edges(sdir: Path, members: Set[str]) -> Edges:
    pattern = re.compile(
        r"""(?:\bfrom\s*|\bimport\s*\(\s*|\brequire\s*\(\s*|\bimport\s+)['"]([^'"\n]+)['"]"""
    )
    edges: Edges = set()
    for path in _source_files(sdir, _JS_EXTENSIONS):
        source = path.relative_to(sdir).as_posix()
        if source not in members:
            continue
        code = re.sub(r"/\*[\s\S]*?\*/|(?m:^\s*//.*$)", " ", _read(path))
        for spec in pattern.findall(code):
            if spec.startswith("."):
                bases = [os.path.join(os.path.dirname(source), spec)]
            elif spec.startswith(("@/", "~/")):
                bases = [f"src/{spec[2:]}", spec[2:]]
            else:
                continue
            for base in bases:
                base = os.path.normpath(base).replace(os.sep, "/")
                candidates = [base] + [base + e for e in _JS_EXTENSIONS] + [f"{base}/index{e}" for e in _JS_EXTENSIONS]
                # TypeScript ESM imports name the compiled file: "./b.js" refers to b.ts or b.tsx.
                stem, extension = os.path.splitext(base)
                if extension in (".js", ".mjs", ".jsx"):
                    candidates += [stem + ".ts", stem + ".tsx"]
                target = next((c for c in candidates if c in members), None)
                if target:
                    if target != source:
                        edges.add((source, target))
                    break
    return edges


def _ruby_edges(sdir: Path, members: Set[str]) -> Edges:
    by_last: Dict[str, List[str]] = {}
    for member in members:
        by_last.setdefault(member.split(".")[-1], []).append(member)
    declaration = re.compile(r"(?m)^\s*(?:class|module)[ \t]+([A-Z][A-Za-z0-9_:]*)")
    edges: Edges = set()
    for path in _source_files(sdir, (".rb",)):
        code = _read(path)
        declared = [d.replace("::", ".") for d in declaration.findall(code)]
        declared = [d for d in declared if d in members]
        if not declared:
            continue
        stem = path.stem.replace("_", "").lower()
        source = next((d for d in declared if d.split(".")[-1].lower() == stem), declared[-1])
        body = re.sub(r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#.*""", " ", code)
        body = declaration.sub(" ", body)
        for reference in re.findall(r"(?<![\w.])[A-Z]\w*(?:::[A-Z]\w*)*", body):
            target = reference.replace("::", ".")
            if target not in members:
                matches = by_last.get(target.split(".")[-1], [])
                target = matches[0] if len(matches) == 1 else None
            if target and target != source and target not in declared:
                edges.add((source, target))
    return edges


def reference_edges(sdir: Path, members: Iterable[str]) -> List[Tuple[str, str]]:
    """Returns sorted (source, target) member pairs referenced inside the service directory."""
    member_set = set(members)
    edges: Edges = set()
    for extract in (_python_edges, _go_edges, _js_edges, _ruby_edges):
        edges |= extract(sdir, member_set)
    return sorted(edges)
