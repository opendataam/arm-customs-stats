from __future__ import annotations

import json
import re

import duckdb

from . import config


def verify_docs() -> None:
    root = config.ROOT
    names = {lang: {path.name for path in (root / "docs" / lang).glob("*.md")} for lang in config.LANGS}
    if not names["en"] or any(names[lang] != names["en"] for lang in config.LANGS):
        raise SystemExit(f"documentation language files differ: {names}")
    for filename in ("README.md", "README.hy.md", "README.ru.md", "CHANGELOG.md"):
        if not (root / filename).exists():
            raise SystemExit(f"missing {filename}")
    files = [root / filename for filename in ("README.md", "README.hy.md", "README.ru.md", "CHANGELOG.md")]
    files += sorted((root / "docs").rglob("*.md"))
    broken = []
    for path in files:
        text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                broken.append(f"{path.relative_to(root)} -> {target}")
    if broken:
        raise SystemExit("broken documentation links:\n" + "\n".join(broken))
    print(f"documentation: OK ({len(files)} Markdown files)")
    verify_notebooks(root)


def verify_notebooks(root) -> None:
    for lang in config.LANGS:
        path = root / "docs" / lang / "examples.ipynb"
        if not path.exists():
            raise SystemExit(f"missing notebook: {path.relative_to(root)}")
        notebook = json.loads(path.read_text(encoding="utf-8"))
        cells = notebook.get("cells", [])
        code = [cell for cell in cells if cell.get("cell_type") == "code"]
        sources = "\n".join("".join(cell.get("source", [])) if isinstance(cell.get("source"), list) else cell.get("source", "") for cell in code)
        outputs = [output for cell in code for output in cell.get("outputs", [])]
        images = sum("image/png" in output.get("data", {}) for output in outputs)
        errors = [output for output in outputs if output.get("output_type") == "error"]
        if len(code) < 10 or "SELECT" not in sources or images < 5 or errors:
            raise SystemExit(f"invalid executed notebook {path.relative_to(root)}: code={len(code)}, plots={images}, errors={len(errors)}")
    print("notebooks: OK (3 languages, SQL and at least 5 plots each)")


def verify() -> None:
    if not config.DUCKDB_PATH.exists():
        raise SystemExit("database not built: run the build command first")
    con = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    try:
        rows = con.execute("SELECT check_name, status, n_issues FROM qc_summary ORDER BY check_name").fetchall()
        for name, status, count in rows:
            print(f"{status:4} {count:8d}  {name}")
        for table in ("meta_file", "meta_sheet", "raw_table_cell", "observation", "raw_html_cell", "dim_label"):
            print(f"{table}: {con.execute(f'SELECT count(*) FROM {table}').fetchone()[0]:,}")
        failed = [name for name, status, _ in rows if status == "FAIL"]
        if failed:
            raise SystemExit("quality checks failed: " + ", ".join(failed))
    finally:
        con.close()
    verify_docs()
