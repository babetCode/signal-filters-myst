"""Python half of scripts/marimo_plugin.mjs, a faster way to run the
jupyter-book-marimo plugin.

The plugin's own executable starts one Python process per `{marimo}`
directive, and MyST waits for each one in turn: about 85 s for this book.
The JavaScript plugin instead keeps each directive's raw data in the tree and
calls this script once per page, which:

1. turns that data into the plugin's own nodes (`plugin.directive_nodes`);
2. compiles the page in this environment (the project .venv), not in a new
   `uv run` environment per page, which left ~250 MB in the uv cache for every
   page on every build;
3. caches the compiled page in .marimo-cache/, keyed on the page's cells and
   marimo config and on the versions it was built with, so an unchanged page
   is not run again.

The page's `pyproject` metadata is still sent to the compiler, so the browser
runtime installs the same packages as before. Here it is only checked against
the installed packages.

On Windows, loading the plugin (`--spec`) also copies the plugin's assets into
content/nb/ (see `stage_windows_assets`).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sys
import tomllib
from contextlib import redirect_stdout
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from jupyter_book_marimo.document import collect_document, replace_document_nodes
from jupyter_book_marimo.plugin import PLUGIN_SPEC, directive_nodes
from jupyter_book_marimo.projection import project_page, stage_assets
from jupyter_book_marimo.protocol import CompiledMarimoPage, MarimoPageRequest
from jupyter_book_marimo.runner import run_page_compiler
from packaging.requirements import InvalidRequirement, Requirement

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJECT_ROOT / ".marimo-cache"  # removed by `make clean`
LOCKFILE = PROJECT_ROOT / "uv.lock"

# Node type that marimo_plugin.mjs gives each directive's raw data.
RAW_DIRECTIVE_NODE = "marimo-directive-data"

# Images that notebooks write as a side effect of running (see the IMAGES_DIR
# cells). A page links to them from its prose as well as from cell outputs, so
# a cached page is only used if every image the whole page links to exists.
PUBLIC_DIR = PROJECT_ROOT / "notebooks" / "public"
PUBLIC_REFERENCE = re.compile(r"notebooks/public/([\w.-]+)")

# Must match PAGES_DIR in sync_notebooks.py
PAGES_DIR = PROJECT_ROOT / "content" / "nb"


def stage_windows_assets() -> None:
    """Pages link to the plugin's assets as "/.jupyter-book-marimo/..."
    (relative to content/), but MyST on Windows looks for that path in the
    page's own folder, so put a copy there. Not needed on Linux and macOS."""
    if os.name == "nt":
        PAGES_DIR.mkdir(parents=True, exist_ok=True)
        stage_assets(root=PAGES_DIR)  # writes PAGES_DIR/.jupyter-book-marimo/


def expand_directives(node: dict[str, Any]) -> None:
    """Replace each raw directive node with the nodes the plugin's own
    executable would have returned for it."""
    children = node.get("children")
    if not isinstance(children, list):
        return
    expanded: list[Any] = []
    for child in children:
        if isinstance(child, dict) and child.get("type") == RAW_DIRECTIVE_NODE:
            expanded.extend(directive_nodes(child["name"], child["data"]))
            continue
        if isinstance(child, dict):
            expand_directives(child)
        expanded.append(child)
    node["children"] = expanded


def environment_digest() -> str:
    """Everything outside a page that can change its compiled output."""
    parts = [
        platform.python_version(),
        version("marimo"),
        version("jupyter-book-marimo"),
        hashlib.sha256(LOCKFILE.read_bytes()).hexdigest() if LOCKFILE.exists() else "",
    ]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def cache_path(page: str, request: MarimoPageRequest) -> Path:
    """One cache file per page, so the cache never grows past the book."""
    if page:
        relative = os.path.relpath(page, PROJECT_ROOT)
        name = re.sub(r"[^\w.-]+", "_", relative)
    else:
        name = request.identity.rsplit(":", 1)[-1]
    return CACHE_DIR / f"{name}.json"


def missing_images(*parts: Any) -> list[str]:
    names = {name for part in parts for name in PUBLIC_REFERENCE.findall(json.dumps(part))}
    return sorted(name for name in names if not (PUBLIC_DIR / name).exists())


def load_cached(path: Path, key: str, tree: dict[str, Any]) -> CompiledMarimoPage | None:
    if os.environ.get("MARIMO_NO_CACHE"):
        return None
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if entry.get("key") != key or missing_images(tree, entry["page"]):
        return None
    return CompiledMarimoPage.from_json(entry["page"])


def store(path: Path, key: str, compiled: CompiledMarimoPage) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"key": key, "page": compiled.to_json()}), encoding="utf-8")
    os.replace(tmp, path)


def unmet_requirements(pyproject: str) -> list[str]:
    """Requirements in a page's script metadata that this environment does not
    satisfy. The page is compiled here, so the build would not use them."""
    try:
        dependencies = tomllib.loads(pyproject).get("dependencies", [])
    except tomllib.TOMLDecodeError as error:
        return [f"could not read the page's pyproject metadata: {error}"]
    problems = []
    for dependency in dependencies:
        try:
            requirement = Requirement(dependency)
        except InvalidRequirement:
            problems.append(f"`{dependency}` is not a valid requirement")
            continue
        if requirement.marker and not requirement.marker.evaluate():
            continue
        try:
            installed = version(requirement.name)
        except PackageNotFoundError:
            problems.append(f"`{dependency}` is not installed in the project environment")
            continue
        if not requirement.specifier.contains(installed, prereleases=True):
            problems.append(
                f"`{dependency}` does not match the installed {requirement.name} {installed}"
            )
    return problems


def transform(tree: dict[str, Any], page: str) -> dict[str, Any]:
    expand_directives(tree)
    document = collect_document(tree)
    if not document.cells:
        replace_document_nodes(tree, {node_id: None for node_id in document.config_node_ids})
        return {"tree": tree, "warnings": [], "cached": False}

    request = document.page_request()
    warnings = [
        f"marimo: {problem}; run `uv sync` or update the notebook's `# /// script` block"
        for problem in unmet_requirements(request.metadata.pyproject)
    ]

    key = f"{request.identity}:{environment_digest()}"
    path = cache_path(page, request)
    compiled = load_cached(path, key, tree)
    cached = compiled is not None
    if compiled is None:
        # external_env=True runs the compiler with this Python. Only this
        # call's environment changes; the page's pyproject still reaches the
        # browser in the compiled notebook code.
        compiled = run_page_compiler(request, external_env=True)
        store(path, key, compiled)

    replace_document_nodes(tree, project_page(document, compiled))
    return {"tree": tree, "warnings": warnings, "cached": cached}


def main() -> None:
    if sys.argv[1:2] == ["--spec"]:
        stage_windows_assets()
        json.dump(PLUGIN_SPEC, sys.stdout)
    elif sys.argv[1:2] == ["--transform"]:
        page = sys.argv[2] if len(sys.argv) > 2 else ""
        tree = json.loads(sys.stdin.buffer.read())
        with redirect_stdout(sys.stderr):  # stdout carries only the result
            result = transform(tree, page)
        json.dump(result, sys.stdout)
    else:
        sys.exit("usage: marimo_plugin.py --spec | --transform [page]")


if __name__ == "__main__":
    main()
