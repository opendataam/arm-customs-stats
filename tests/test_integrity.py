import json
from types import SimpleNamespace

import pytest

from arm_customs_stats import config
from arm_customs_stats.build import validate_raw_file
from arm_customs_stats.fetch import download
from arm_customs_stats.utils import sha256_file


def record(file_id="f1", ext="xlsx", **kwargs):
    return {"file_id": file_id, "url": f"https://example.test/{file_id}", "source_path": f"/{file_id}", "ext": ext, **kwargs}


def test_validate_raw_file_checks_size_and_hash(tmp_path):
    path = tmp_path / "source.xlsx"
    path.write_bytes(b"content")
    expected = {"file_id": "f1", "size_bytes": 7, "sha256": sha256_file(path)}

    validate_raw_file(expected, path)
    with pytest.raises(ValueError, match="size mismatch"):
        validate_raw_file({**expected, "size_bytes": 8}, path)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        validate_raw_file({**expected, "sha256": "0" * 64}, path)


def configure_fetch(monkeypatch, tmp_path, records, content):
    catalog = tmp_path / "catalog"
    files = tmp_path / "files"
    catalog.mkdir()
    files.mkdir()
    (catalog / "files.json").write_text(json.dumps(records))
    monkeypatch.setattr(config, "CATALOG_DIR", catalog)
    monkeypatch.setattr(config, "FILES_DIR", files)

    class FakeClient:
        def __init__(self, delay):
            pass

        def get(self, url, **kwargs):
            return SimpleNamespace(content=content)

    monkeypatch.setattr("arm_customs_stats.fetch.Client", FakeClient)
    return catalog, files


def test_download_is_atomic_and_records_source_change(monkeypatch, tmp_path):
    previous_hash = "0" * 64
    catalog, files = configure_fetch(monkeypatch, tmp_path, [record(sha256=previous_hash)], b"PK\x03\x04new-content")

    rows = download(workers=1)

    target = files / "f1.xlsx"
    assert target.read_bytes() == b"PK\x03\x04new-content"
    assert not (files / "f1.xlsx.part").exists()
    assert rows[0]["previous_sha256"] == previous_hash
    assert rows[0]["content_changed"] is True
    assert rows[0]["sha256"] == sha256_file(target)
    assert not json.loads((catalog / "files.json").read_text())[0].get("error")


def test_cached_html_is_rejected_without_network(monkeypatch, tmp_path):
    catalog, files = configure_fetch(monkeypatch, tmp_path, [], b"")
    target = files / "f1.xlsx"
    target.write_bytes(b"<html>error</html>")
    rec = record(size_bytes=target.stat().st_size, sha256=sha256_file(target), detected_format="zip")
    (catalog / "files.json").write_text(json.dumps([rec]))

    with pytest.raises(RuntimeError, match="files failed"):
        download(workers=1)

    assert "html" in json.loads((catalog / "files.json").read_text())[0]["error"]


def test_failed_replacement_preserves_existing_file(monkeypatch, tmp_path):
    original = b"PK\x03\x04original"
    catalog, files = configure_fetch(monkeypatch, tmp_path, [], b"<html>error</html>")
    target = files / "f1.xlsx"
    target.write_bytes(original)
    rec = record(size_bytes=len(original), sha256=sha256_file(target), detected_format="zip")
    (catalog / "files.json").write_text(json.dumps([rec]))

    with pytest.raises(RuntimeError, match="files failed"):
        download(force=True, workers=1)

    assert target.read_bytes() == original
    assert not (files / "f1.xlsx.part").exists()
