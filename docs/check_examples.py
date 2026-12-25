#!/usr/bin/env python3
"""Compare the tables and the imports of the pages with the source.

Standard library only. The script reads the source as an AST and never imports
the package. Exit code 1 when a page and the source differ.
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
# the pages do not name this preset
UNNAMED_PRESETS = {"hierarchical_hubs"}
errors = []


def parse(path):
    return ast.parse((ROOT / path).read_text(encoding="utf-8"))


def definitions(body):
    return {n.name: n for n in body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


def decorators(node):
    return [ast.unparse(d) for d in node.decorator_list]


def public_methods(path, name):
    cls = definitions(parse(path).body)[name]
    return {n: f for n, f in definitions(cls.body).items()
            if not n.startswith("_") and "property" not in decorators(f)}


def arguments(func):
    """``{name: default or None}`` in signature order, without self."""
    a = func.args
    positional = a.posonlyargs + a.args
    found = {}
    if a.vararg:
        found["*" + a.vararg.arg] = None
    defaults = [None] * (len(positional) - len(a.defaults)) + a.defaults
    for arg, default in zip(positional, defaults):
        if arg.arg != "self":
            found[arg.arg] = default
    if a.kwonlyargs and not a.vararg:
        found["*"] = None
    for arg, default in zip(a.kwonlyargs, a.kw_defaults):
        found[arg.arg] = default
    if a.kwarg:
        found["**" + a.kwarg.arg] = None
    return {k: None if v is None else ast.unparse(v).replace("'", '"')
            for k, v in found.items()}


def signature(func):
    parts = [k if v is None else f"{k}={v}" for k, v in arguments(func).items()]
    return f"{func.name}({', '.join(parts)})"


def rows(page, header, second=None):
    """Cells of each table of ``page`` whose first header cell is ``header``."""
    found, inside = [], False
    for line in (ROOT / page).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            inside = False
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == header and second in (None, cells[1]):
            inside = True
        elif inside and not set(cells[0]) <= set(":- "):
            found.append(cells)
    return found


def first_code(page, header):
    return [re.findall(r"`([^`]+)`", r[0])[0] for r in rows(page, header)]


def compare(what, documented, source):
    documented, source = sorted(documented), sorted(source)
    print(f"{what}: {len(documented)} in the page, {len(source)} in the source")
    if documented != source:
        errors.append(f"{what}: page only {sorted(set(documented) - set(source))}, "
                      f"source only {sorted(set(source) - set(documented))}")


topology = public_methods("hivescope/topology.py", "TopologyBuilder")
compare("builder methods", first_code("docs/topologies.md", "Builder method"),
        [signature(f) for f in topology.values()])

connect = arguments(public_methods("hivescope/node.py", "SatelliteNode")["connect"])
del connect["master"]
compare("connect() arguments",
        [f"{r[0].strip('`')}={r[1].strip('`')}"
         for r in rows("docs/topologies.md", "Argument of `connect()`")],
        [f"{k}={v}" for k, v in connect.items()])

presets = definitions(parse("hivescope/scenarios.py").body)
compare("presets", first_code("docs/topologies.md", "Preset"),
        [signature(f) for n, f in presets.items() if n not in UNNAMED_PRESETS])

recorder = public_methods("hivescope/recorder.py", "MessageRecorder")
compare("recorder methods", first_code("docs/assertions.md", "Recorder method"),
        [signature(f) for f in recorder.values()])

helpers = {n: f for n, f in definitions(parse("hivescope/assertions.py").body).items()
           if n.startswith("assert_")}
compare("assertion helpers", first_code("docs/assertions.md", "Helper"),
        [signature(f) for f in helpers.values()])

init = parse("hivescope/__init__.py")
exported = next(ast.literal_eval(n.value) for n in init.body
                if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "__all__")
text = (ROOT / "docs/assertions.md").read_text(encoding="utf-8")
listed = re.search(r"Import these from `hivescope\.assertions`:(.*?)\n\n", text, re.S).group(1)
compare("helpers not exported by hivescope", re.findall(r"`(\w+)`", listed),
        [n for n in helpers if n not in exported])

fixtures = definitions(parse("hivescope/pytest_fixtures.py").body)
compare("fixtures", first_code("docs/pytest.md", "Fixture"),
        [n for n, f in fixtures.items()
         if any(d.startswith("pytest.fixture") for d in decorators(f))])

compare("templates", first_code("docs/pytest.md", "Template"),
        [p.name for p in (ROOT / "templates").glob("test_template_*.py")])

ovoscope = public_methods("hivescope/plugins/ovoscope_agent.py", "OvoscopeAgentProtocol")
compare("OvoscopeAgentProtocol methods", first_code("docs/backends.md", "Method"),
        [signature(f) for f in ovoscope.values()])

lane = public_methods("hivescope/link.py", "Lane")
compare("link faults",
        [name for r in rows("docs/faults.md", "Method", "Effect on the chosen frame")
         for name in re.findall(r"`(\w+)\(", r[0])],
        [n for n in lane if n not in {"send", "inject", "replay"}])

# each Python block parses, and each name that it imports from hivescope exists
blocks = imports = 0
for page in PAGES:
    for block in re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S):
        blocks += 1
        try:
            tree = ast.parse(block)
        except SyntaxError as error:
            errors.append(f"{page.name}: a Python block does not parse: {error}")
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom) or node.module.split(".")[0] != "hivescope":
                continue
            path = Path(*node.module.split("."))
            path = path / "__init__.py" if (ROOT / path).is_dir() else path.with_suffix(".py")
            if not (ROOT / path).is_file():
                errors.append(f"{page.name}: no module {node.module}")
                continue
            body = list(ast.walk(parse(path)))
            names = {n.name for n in body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
            names |= {a.asname or a.name for n in body if isinstance(n, ast.ImportFrom)
                      for a in n.names}
            for alias in node.names:
                imports += 1
                if alias.name not in names:
                    errors.append(f"{page.name}: {node.module} has no {alias.name}")
print(f"Python blocks: {blocks}, names imported from hivescope: {imports}")

for error in errors:
    print("FAIL", error)
print(f"differences: {len(errors)}")
sys.exit(1 if errors else 0)
