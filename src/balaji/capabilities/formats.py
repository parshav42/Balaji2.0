"""Bounded extraction for approved local documents using lightweight parsers."""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path
from typing import Any

from defusedxml import ElementTree

TEXT_FORMATS = {
    ".txt",
    ".md",
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".html",
    ".css",
    ".c",
    ".cpp",
    ".java",
    ".rs",
    ".go",
    ".sql",
    ".csv",
}
FORMATS = TEXT_FORMATS | {".pdf", ".pptx", ".docx", ".xlsx"}
MAX_EXPANDED = 12 * 1024 * 1024


def extract_archive(data: bytes, suffix: str) -> list[tuple[int | None, str]]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = archive.infolist()
        if len(files) > 1000 or sum(item.file_size for item in files) > MAX_EXPANDED:
            raise ValueError("Document archive exceeds extraction limits")

        def xml(name: str) -> Any:
            raw = archive.read(name)
            if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                raise ValueError("Document XML declarations are unsafe")
            return ElementTree.fromstring(raw)

        if suffix == ".pptx":
            import re

            numbers = sorted(
                int(m[1])
                for item in files
                if (m := re.fullmatch(r"ppt/slides/slide([1-9][0-9]{0,3})\.xml", item.filename))
            )
            return [
                (number, "\n".join(t.text or "" for t in xml(f"ppt/slides/slide{number}.xml").findall(".//{*}t")))
                for number in numbers[:30]
            ]
        if suffix == ".docx":
            root = xml("word/document.xml")
            return [
                (None, "\n".join("".join(t.text or "" for t in p.findall(".//{*}t")) for p in root.findall(".//{*}p")))
            ]
        shared = (
            [
                "".join(t.text or "" for t in item.findall(".//{*}t"))
                for item in xml("xl/sharedStrings.xml").findall(".//{*}si")
            ]
            if "xl/sharedStrings.xml" in archive.namelist()
            else []
        )
        pages: list[tuple[int | None, str]] = []
        for index, name in enumerate(
            sorted(
                name for name in archive.namelist() if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
            )[:30],
            1,
        ):
            lines = []
            for row in xml(name).findall(".//{*}row"):
                values = []
                for cell in row.findall("{*}c"):
                    value = cell.findtext("{*}v") or "".join(t.text or "" for t in cell.findall(".//{*}t"))
                    if cell.get("t") == "s" and value.isdigit():
                        value = shared[int(value)] if int(value) < len(shared) else ""
                    values.append(value)
                lines.append(" | ".join(values))
            pages.append((index, "\n".join(lines)))
        return pages


def extract(name: str, data: bytes) -> list[tuple[int | None, str]]:
    suffix = Path(name).suffix.lower()
    if suffix in {".docx", ".xlsx", ".pptx"}:
        try:
            return extract_archive(data, suffix)
        except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
            raise ValueError("Invalid Office document") from exc
    if suffix in TEXT_FORMATS:
        text = data.decode("utf-8-sig")
        if suffix == ".csv":
            text = "\n".join(" | ".join(row) for row in csv.reader(io.StringIO(text)))
        return [(None, text)]
    raise ValueError("Unsupported document format")
