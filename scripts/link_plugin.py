"""Windows dev shim for jupyter-book-marimo.

Copy the plugin's assets into content/nb/. The plugin links to them as
"/.jupyter-book-marimo/..." (relative to content/), but MyST on Windows
looks for that path in the page's own folder.

(The plugin itself is loaded from scripts/marimo_plugin.mjs, which needs no
Windows workaround.)
"""

import os
from pathlib import Path

from jupyter_book_marimo.projection import stage_assets

PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Must match PAGES_DIR in sync_notebooks.py
PAGES_DIR = PROJECT_ROOT / "content" / "nb"


def main() -> None:
    if os.name != "nt":
        return  # not needed on Linux and macOS

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    stage_assets(root=PAGES_DIR)  # writes PAGES_DIR/.jupyter-book-marimo/


if __name__ == "__main__":
    main()
