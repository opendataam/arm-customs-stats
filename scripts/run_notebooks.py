from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path

import nbformat
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient
from nbformat.sign import NotebookNotary
from traitlets.config import Config

ROOT = Path(__file__).resolve().parents[1]
KERNEL = "python3"


def run(path: Path) -> None:
    notebook = nbformat.read(path, as_version=4)
    config = Config()
    with tempfile.TemporaryDirectory(prefix="nbkernel-") as temporary:
        if sys.platform != "win32":
            config.KernelManager.transport = "ipc"
            config.KernelManager.ip = str(Path(temporary) / "kernel")
        started = time.monotonic()
        NotebookClient(
            notebook,
            config=config,
            timeout=300,
            kernel_name=KERNEL,
            record_timing=False,
            resources={"metadata": {"path": str(path.parent)}},
        ).execute()
    for cell in notebook.cells:
        cell.metadata.pop("execution", None)
    spec = KernelSpecManager().get_kernel_spec(KERNEL)
    notebook.metadata["kernelspec"] = {"display_name": spec.display_name, "language": spec.language, "name": KERNEL}
    NotebookNotary().sign(notebook)
    nbformat.write(notebook, path)
    code_cells = sum(cell.cell_type == "code" for cell in notebook.cells)
    images = sum("image/png" in output.get("data", {}) for cell in notebook.cells if cell.cell_type == "code" for output in cell.get("outputs", []))
    if images < 5:
        raise RuntimeError(f"{path}: expected at least five saved plots, found {images}")
    print(f"{path.relative_to(ROOT)}: {code_cells} code cells, {images} plots, {time.monotonic() - started:.0f}s, outputs saved")


def main() -> None:
    for lang in ("en", "hy", "ru"):
        run(ROOT / "docs" / lang / "examples.ipynb")


if __name__ == "__main__":
    main()
