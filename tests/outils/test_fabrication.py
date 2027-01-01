"""La page des écrans se fabrique une fois, même quand les tests tournent en plusieurs parts."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from conftest import fabriquer

# Comme le vrai outil : il efface l'ancienne page, prend son temps, puis écrit la nouvelle.
FAUSSE_FABRICATION = """
const fs = require("node:fs");
fs.appendFileSync("node_modules/fabrications.txt", "une ");
fs.rmSync("dist", { recursive: true, force: true });
setTimeout(() => {
  fs.mkdirSync("dist", { recursive: true });
  fs.writeFileSync("dist/index.html", "la page");
}, 500);
"""


def test_deux_parts_ne_fabriquent_la_page_qu_une_fois(tmp_path: Path) -> None:
    """Sinon, la seconde efface la page que la première affiche déjà."""
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "package.json").write_text(
        json.dumps({"scripts": {"build": "node fabriquer.cjs"}}), encoding="utf-8"
    )
    (tmp_path / "fabriquer.cjs").write_text(FAUSSE_FABRICATION, encoding="utf-8")
    with ThreadPoolExecutor(2) as parts:
        pages = list(parts.map(fabriquer, [tmp_path, tmp_path]))
    fabrications = (tmp_path / "node_modules" / "fabrications.txt").read_text(encoding="utf-8")
    assert fabrications.split() == ["une"]
    assert [page.read_text(encoding="utf-8") for page in pages] == ["la page", "la page"]
