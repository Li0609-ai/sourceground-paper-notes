#!/usr/bin/env python3
"""SourceGround prepare_pack: turn the actual supplied paper into an anchor pack.

The pack is a READING AID, not a summary and not a source of truth. Every anchor
points to a block extracted from the supplied file. The agent must still read the
paper, identify its real section structure, write the notes, and choose quotes.

Stdlib only outside PDF/DOCX extraction:
  * PDF: PyMuPDF (import name fitz/pymupdf) or pypdf
  * DOCX: python-docx, with a zip/XML text fallback
  * TXT/MD/RST/HTML: standard library
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Iterable

VERSION = "1.3.0"
PACK_SCHEMA = "sourceground.pack/1.0"
SUPPORTED = {".pdf", ".docx", ".txt", ".md", ".markdown", ".rst", ".html", ".htm"}
IGNORED_NAMES = {
    "case.json", "task.md", "challenge.json", "config.json", "skill.md",
    "readme.md", "license", "license.txt",
}
IGNORED_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}
MAX_CHUNK_CHARS = 2200


class ExtractionIssue(Exception):
    def __init__(self, status: str, reason: str):
        super().__init__(reason)
        self.status = status
        self.reason = reason


def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def write_json(path: Path, obj: Any) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def compact(s: str) -> str:
    return re.sub(r"\s+", "", s)


def norm_match(s: str) -> str:
    """Mirror the normalizer used by finalize.py (kept in both scripts)."""
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "")
    s = re.sub(r"-\s*\n\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.casefold()


def tidy(s: str) -> str:
    """Keep wording and symbols; only normalize extraction noise."""
    if not isinstance(s, str):
        return ""
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    s = s.replace("\x00", "").replace("\u00ad", "")
    s = "".join(ch for ch in s if ch == "\n" or ch == "\t" or ord(ch) >= 32)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in s.split("\n")]
    out: list[str] = []
    blank = False
    for line in lines:
        if line:
            out.append(line)
            blank = False
        elif out and not blank:
            out.append("")
            blank = True
    return "\n".join(out).strip()


def chunk_text(text: str, limit: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split an over-long extracted block at sentence-ish boundaries."""
    if len(text) <= limit:
        return [text] if text.strip() else []
    pieces = re.split(r"(?<=[.!?。！？;；])\s+", text)
    chunks: list[str] = []
    cur = ""
    for piece in pieces:
        if len(piece) > limit:
            if cur.strip():
                chunks.append(cur.strip())
                cur = ""
            while len(piece) > limit:
                cut = piece.rfind(" ", 0, limit)
                if cut < limit // 2:
                    cut = limit
                chunks.append(piece[:cut].strip())
                piece = piece[cut:].strip()
            cur = piece + " "
        elif len(cur) + len(piece) + 1 <= limit:
            cur += piece + " "
        else:
            if cur.strip():
                chunks.append(cur.strip())
            cur = piece + " "
    if cur.strip():
        chunks.append(cur.strip())
    return [c for c in chunks if c.strip()]


def _case_path(input_root: Path) -> Path:
    return input_root / "case.json" if input_root.is_dir() else input_root.parent / "case.json"


def load_case(input_root: Path) -> dict[str, Any]:
    p = _case_path(input_root)
    if not p.is_file():
        return {}
    try:
        obj = json.loads(p.read_text(encoding="utf-8-sig"))
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def detect_case_id(case: dict[str, Any]) -> str | None:
    for key in ("case_id", "caseId", "id", "input_id"):
        val = case.get(key)
        if isinstance(val, (str, int)) and str(val).strip():
            return str(val).strip()
    return None


def _json_strings(obj: Any) -> Iterable[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, list):
        for item in obj:
            yield from _json_strings(item)
    elif isinstance(obj, dict):
        for val in obj.values():
            yield from _json_strings(val)


def discover_source(base: Path, case: dict[str, Any], explicit: str | None) -> tuple[Path | None, list[str], str]:
    if explicit:
        candidates = [Path(explicit), base / explicit]
        for p in candidates:
            if p.is_file():
                return p.resolve(), [], "explicit --paper"
        return None, [explicit], "explicit --paper path does not exist"

    referenced: dict[str, Path] = {}
    for raw in _json_strings(case):
        val = raw.strip()
        if len(val) > 500 or "://" in val or Path(val).suffix.lower() not in SUPPORTED:
            continue
        p = Path(val)
        tries = [p] if p.is_absolute() else [base / p, p]
        for q in tries:
            try:
                if q.is_file():
                    referenced[str(q.resolve()).casefold()] = q.resolve()
                    break
            except OSError:
                pass
    if len(referenced) == 1:
        return next(iter(referenced.values())), [], "path referenced by case.json"
    if len(referenced) > 1:
        names = sorted(p.name for p in referenced.values())
        return None, names, "case.json references multiple supported files; choose with --paper"

    on_disk: dict[str, Path] = {}
    if base.is_dir():
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.startswith(".")]
            for name in filenames:
                p = Path(dirpath) / name
                if p.suffix.lower() in SUPPORTED and name.casefold() not in IGNORED_NAMES:
                    try:
                        if p.is_file() and p.stat().st_size > 0:
                            on_disk[str(p.resolve()).casefold()] = p.resolve()
                    except OSError:
                        pass
    if len(on_disk) == 1:
        return next(iter(on_disk.values())), [], "only supported candidate under input directory"
    if not on_disk:
        return None, [], "no supported paper file found under input directory"
    return None, sorted(p.name for p in on_disk.values()), "multiple supported files found; choose with --paper"


def split_plain_text(text: str) -> list[str]:
    blocks: list[str] = []
    for part in re.split(r"\n[ \t]*\n+", text):
        part = tidy(part)
        if part:
            blocks.extend(chunk_text(part))
    return blocks


def extract_text_file(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    encodings = ["utf-8-sig", "utf-8", "utf-16", "gb18030", "big5", "latin-1"]
    chosen = None
    text = ""
    for enc in encodings:
        try:
            text = data.decode(enc)
            if "\x00" in text and enc != "utf-16":
                continue
            chosen = enc
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    if chosen is None:
        raise ExtractionIssue("unreadable", "text encoding could not be decoded")

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    blocks: list[dict[str, Any]] = []
    i = 0
    while i < len(lines):
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i >= len(lines):
            break
        start = i + 1
        if re.match(r"^\s{0,3}#{1,6}\s+", lines[i]):
            raw = lines[i]
            i += 1
            end = i
        else:
            group: list[str] = []
            while i < len(lines) and lines[i].strip():
                group.append(lines[i])
                i += 1
            raw = "\n".join(group)
            end = i
        for piece in split_plain_text(tidy(raw)):
            blocks.append({"text": piece, "bbox": None, "kind": "text",
                           "locator": f"lines {start}-{end}"})
    return {
        "extractor": f"stdlib text decoder ({chosen})",
        "pages": [{"number": None, "label": None, "blocks": blocks}],
        "metadata": {"format": path.suffix.lower()},
        "toc": [],
        "layout_hints": [],
    }


def extract_docx(path: Path) -> dict[str, Any]:
    blocks: list[dict[str, Any]] = []
    try:
        import docx  # type: ignore
        from docx.table import Table  # type: ignore
        from docx.text.paragraph import Paragraph  # type: ignore

        doc = docx.Document(str(path))
        para_no = 0
        table_no = 0
        for child in doc.element.body.iterchildren():
            tag = str(child.tag)
            if tag.endswith("}p"):
                para_no += 1
                txt = tidy(Paragraph(child, doc).text)
                if txt:
                    for piece in chunk_text(txt):
                        blocks.append({"text": piece, "bbox": None, "kind": "text",
                                       "locator": f"paragraph {para_no}"})
            elif tag.endswith("}tbl"):
                table_no += 1
                tbl = Table(child, doc)
                for r, row in enumerate(tbl.rows, 1):
                    for c, cell in enumerate(row.cells, 1):
                        txt = tidy(cell.text)
                        if txt:
                            for piece in chunk_text(txt):
                                blocks.append({"text": piece, "bbox": None, "kind": "table",
                                               "locator": f"table {table_no}, row {r}, col {c}"})
        core = doc.core_properties
        meta = {"format": "docx", "title": core.title or None, "author": core.author or None}
        extractor = "python-docx"
    except Exception as exc:
        import zipfile
        import xml.etree.ElementTree as ET

        try:
            with zipfile.ZipFile(path) as zf:
                xml = zf.read("word/document.xml")
            root = ET.fromstring(xml)
        except Exception as exc2:
            raise ExtractionIssue("unreadable", f"DOCX could not be opened: {type(exc2).__name__}") from exc2
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        para_no = 0
        for node in root.iter():
            if node.tag == ns + "p":
                txt = tidy("".join(t.text or "" for t in node.iter(ns + "t")))
                if txt:
                    para_no += 1
                    for piece in chunk_text(txt):
                        blocks.append({"text": piece, "bbox": None, "kind": "text",
                                       "locator": f"WordprocessingML paragraph {para_no}"})
        meta = {"format": "docx", "title": None, "author": None}
        extractor = "stdlib zip/WordprocessingML fallback"
    return {"extractor": extractor, "pages": [{"number": None, "label": None, "blocks": blocks}],
            "metadata": meta, "toc": [], "layout_hints": []}


class _HtmlBlocks(__import__("html.parser").parser.HTMLParser):
    BLOCK_TAGS = {"p", "div", "section", "article", "main", "header", "footer", "h1", "h2", "h3", "h4", "h5", "h6",
                  "li", "tr", "td", "th", "blockquote", "pre", "br", "hr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[str] = []
        self.buf: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in {"script", "style"}:
            self.skip += 1
        elif tag in self.BLOCK_TAGS and not self.skip:
            self.flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self.skip:
            self.skip -= 1
        elif tag in self.BLOCK_TAGS and not self.skip:
            self.flush()

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.buf.append(data)

    def flush(self) -> None:
        txt = tidy("".join(self.buf))
        if txt:
            self.items.append(txt)
        self.buf = []


def extract_html(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    text = None
    for enc in ("utf-8-sig", "utf-8", "utf-16", "gb18030", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeError:
            continue
    if text is None:
        raise ExtractionIssue("unreadable", "HTML encoding could not be decoded")
    parser = _HtmlBlocks()
    parser.feed(text)
    parser.close()
    parser.flush()
    blocks = [{"text": piece, "bbox": None, "kind": "text", "locator": f"HTML text block {i}"}
              for i, item in enumerate(parser.items, 1) for piece in chunk_text(item)]
    return {"extractor": "stdlib html.parser", "pages": [{"number": None, "label": None, "blocks": blocks}],
            "metadata": {"format": "html"}, "toc": [], "layout_hints": []}


def _safe_page_label(page: Any, i: int) -> str:
    try:
        label = page.get_label()
        return str(label) if label else str(i)
    except Exception:
        return str(i)


def _pdf_blocks_from_fitz(doc: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    pages: list[dict[str, Any]] = []
    hints: list[str] = []
    for i, page in enumerate(doc, 1):
        rect = page.rect
        raw_blocks = page.get_text("blocks", sort=False)
        blocks: list[dict[str, Any]] = []
        left_chars = right_chars = 0
        for item in raw_blocks:
            if len(item) < 7 or item[6] != 0:
                continue
            raw_text = tidy(str(item[4]))
            if not raw_text:
                continue
            bbox = [round(float(item[0]), 2), round(float(item[1]), 2),
                    round(float(item[2]), 2), round(float(item[3]), 2)]
            for piece in chunk_text(raw_text):
                blocks.append({"text": piece, "bbox": bbox, "kind": "text", "locator": ""})
            if rect.width > 0:
                center = (float(item[0]) + float(item[2])) / 2
                chars = len(compact(raw_text))
                if center < rect.width * 0.47:
                    left_chars += chars
                elif center > rect.width * 0.53:
                    right_chars += chars
        if left_chars > 250 and right_chars > 250:
            hints.append(f"PDF page {i}: text appears on both left and right halves; inspect page image / reading order if sentences jump.")
        if not blocks:
            plain = tidy(page.get_text("text", sort=False))
            for piece in split_plain_text(plain):
                blocks.append({"text": piece, "bbox": None, "kind": "text", "locator": ""})
        pages.append({"number": i, "label": _safe_page_label(page, i), "blocks": blocks})
    toc: list[dict[str, Any]] = []
    try:
        for level, title, pageno in doc.get_toc(simple=True):
            if isinstance(pageno, int) and pageno > 0 and str(title).strip():
                toc.append({"level": int(level), "title": str(title).strip(), "page": pageno})
    except Exception:
        pass
    return pages, toc, hints


def extract_pdf(path: Path) -> dict[str, Any]:
    fitz = None
    try:
        import pymupdf as fitz  # type: ignore
    except Exception:
        try:
            import fitz  # type: ignore
        except Exception:
            fitz = None

    if fitz is not None:
        try:
            doc = fitz.open(str(path))
            if getattr(doc, "needs_pass", False) or getattr(doc, "is_encrypted", False):
                doc.close()
                raise ExtractionIssue("unreadable_encrypted", "PDF is encrypted/password-protected; do not bypass its permissions")
            pages, toc, hints = _pdf_blocks_from_fitz(doc)
            meta = dict(doc.metadata or {})
            doc.close()
            return {"extractor": f"PyMuPDF {getattr(fitz, '__version__', 'unknown')}", "pages": pages,
                    "metadata": {"format": "pdf", "title": meta.get("title") or None,
                                 "author": meta.get("author") or None}, "toc": toc, "layout_hints": hints}
        except ExtractionIssue:
            raise
        except Exception as exc:
            fitz_error = f"{type(exc).__name__}: {str(exc)[:160]}"
    else:
        fitz_error = ""

    try:
        from pypdf import PdfReader  # type: ignore
    except Exception as exc:
        raise ExtractionIssue("extractor_unavailable",
                              "Neither PyMuPDF nor pypdf is importable. Install one PDF text extractor or use the platform PDF tool.") from exc
    try:
        reader = PdfReader(str(path), strict=False)
        if getattr(reader, "is_encrypted", False):
            ok = False
            try:
                ok = bool(reader.decrypt(""))
            except Exception:
                ok = False
            if not ok:
                raise ExtractionIssue("unreadable_encrypted", "PDF is encrypted/password-protected; do not bypass its permissions")
        pages: list[dict[str, Any]] = []
        for i, page in enumerate(reader.pages, 1):
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            blocks: list[dict[str, Any]] = []
            for part in split_plain_text(text):
                blocks.append({"text": part, "bbox": None, "kind": "text", "locator": ""})
            pages.append({"number": i, "label": str(i), "blocks": blocks})
        toc: list[dict[str, Any]] = []
        try:
            def flatten(items: Any, depth: int = 1) -> None:
                for item in items:
                    if isinstance(item, list):
                        flatten(item, depth + 1)
                        continue
                    title = getattr(item, "title", None)
                    try:
                        pageno = reader.get_destination_page_number(item) + 1
                    except Exception:
                        pageno = 0
                    if title and pageno > 0:
                        toc.append({"level": depth, "title": str(title), "page": int(pageno)})
            flatten(reader.outline)
        except Exception:
            toc = []
        md = reader.metadata or {}
        return {"extractor": "pypdf", "pages": pages,
                "metadata": {"format": "pdf", "title": str(md.get("/Title") or "") or None,
                             "author": str(md.get("/Author") or "") or None},
                "toc": toc, "layout_hints": []}
    except ExtractionIssue:
        raise
    except Exception as exc:
        detail = f"{type(exc).__name__}: {str(exc)[:160]}"
        if fitz_error:
            detail = f"PyMuPDF: {fitz_error}; pypdf: {detail}"
        raise ExtractionIssue("unreadable", "PDF could not be opened or text extracted: " + detail) from exc


def extract_source(path: Path) -> dict[str, Any]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_pdf(path)
    if ext == ".docx":
        return extract_docx(path)
    if ext in {".html", ".htm"}:
        return extract_html(path)
    if ext in {".txt", ".md", ".markdown", ".rst"}:
        return extract_text_file(path)
    raise ExtractionIssue("unsupported_format", f"Unsupported source extension: {ext}")


def heading_cue(line: str) -> tuple[bool, str]:
    raw = line.strip()
    if not raw:
        return False, ""
    raw = re.sub(r"^\s{0,3}#{1,6}\s+", "", raw).strip()
    raw = raw.strip("*_` ")
    if len(raw) < 2 or len(raw) > 120:
        return False, ""
    if raw.endswith((".", "。", "!", "！", "?", "？", ";", "；", ",")):
        if not re.match(r"^(?:[A-Z]|[IVXLC]+|\d+)\.$", raw):
            return False, ""
    words = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", raw)
    common = re.compile(
        r"^(?:abstract|summary|introduction|background|related work|literature review|methods?|methodology|"
        r"materials and methods|data and methods|study design|experimental|experiments?|results?|discussion|"
        r"conclusions?|concluding remarks|limitations?|future work|acknowledg(?:e)?ments?|references|bibliography|"
        r"appendi(?:x|ces)|supplementary(?: material)?|funding|data availability|code availability|"
        r"conflicts? of interest|competing interests?|author contributions?|ethics statement|keywords?)$",
        re.IGNORECASE,
    )
    if common.match(raw.strip(": ")):
        return True, "common_heading_name"
    numbered = re.match(r"^(?:\d+(?:\.\d+)*|[IVXLC]+|[A-Z])[.)]?\s+[A-Z\u4e00-\u9fff]", raw)
    if numbered and len(words) <= 16 and not re.search(r"[.!?。！？]\s+\w", raw):
        return True, "numbered_heading_pattern"
    if re.match(r"^(?:第?[一二三四五六七八九十百]+[章节部分]|[一二三四五六七八九十]+[、.．])\s*\S+", raw):
        return True, "cjk_heading_pattern"
    letters = [c for c in raw if c.isalpha()]
    if len(letters) >= 4 and raw.upper() == raw and len(words) <= 12:
        return True, "all_caps_short_line"
    return False, ""


def find_outline(blocks: list[dict[str, Any]], toc: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_page: dict[int, list[dict[str, Any]]] = {}
    for b in blocks:
        if isinstance(b.get("page"), int):
            by_page.setdefault(b["page"], []).append(b)
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in toc:
        page = item.get("page")
        title = str(item.get("title", "")).strip()
        if not isinstance(page, int) or page not in by_page or not title:
            continue
        needle = norm_match(re.sub(r"^\s{0,3}#{1,6}\s+", "", title))
        chosen = None
        for b in by_page[page]:
            hay = norm_match(b["text"])
            if needle and (needle in hay or hay in needle):
                chosen = b
                break
        if chosen is None and by_page[page]:
            chosen = by_page[page][0]
        if chosen is not None:
            candidates.append({"label": title, "anchor": chosen["anchor"], "page": page,
                               "source": "embedded_outline", "confidence": "high" if chosen else "medium"})
            seen.add(chosen["anchor"])
    for b in blocks:
        txt = b["text"]
        nonempty = [ln for ln in txt.splitlines() if ln.strip()]
        if not nonempty:
            continue
        for line in nonempty[:2]:
            hit, why = heading_cue(line)
            if hit and b["anchor"] not in seen:
                label = re.sub(r"^\s{0,3}#{1,6}\s+", "", line.strip()).strip("*_` ")
                candidates.append({"label": label, "anchor": b["anchor"], "page": b.get("page"),
                                   "source": "heuristic", "confidence": "medium", "cue": why})
                seen.add(b["anchor"])
                break
    return candidates


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build a page/block anchor pack from the actual supplied paper.")
    ap.add_argument("--input", required=True, help="/input directory (or case.json path)")
    ap.add_argument("--work", required=True, help="pack output directory under /app/work")
    ap.add_argument("--paper", help="explicit paper path if discovery is ambiguous")
    ap.add_argument("--version", action="store_true")
    args = ap.parse_args(argv)
    if args.version:
        print(VERSION)
        return 0

    t0 = time.time()
    input_arg = Path(args.input)
    base = input_arg if input_arg.is_dir() else input_arg.parent
    case = load_case(input_arg)
    case_id = detect_case_id(case)
    out = Path(args.work)
    out.mkdir(parents=True, exist_ok=True)
    paper, names, why = discover_source(base, case, args.paper)
    created = utc_now()
    if paper is None:
        manifest = {
            "schema": PACK_SCHEMA, "skill": "sourceground-paper-notes", "skill_version": VERSION,
            "created_at": created, "case_id": case_id, "extraction_status": "no_source" if not names else "ambiguous_source",
            "reason": why, "candidates": names, "source": None, "block_count": 0, "page_count": 0,
            "warnings": ["No text was guessed. Specify --paper PATH after inspecting the actual input."],
        }
        write_json(out / "manifest.json", manifest)
        write_json(out / "outline_candidates.json", [])
        write_text(out / "blocks.jsonl", "")
        print(json.dumps({"status": manifest["extraction_status"], "reason": why, "candidates": names,
                          "manifest": str(out / "manifest.json")}, ensure_ascii=False, indent=2))
        return 0

    meta: dict[str, Any] = {
        "schema": PACK_SCHEMA, "skill": "sourceground-paper-notes", "skill_version": VERSION,
        "created_at": created, "case_id": case_id, "source": None, "extraction_status": "unreadable",
        "warnings": [], "layout_hints": [], "block_count": 0, "page_count": 0, "toc_candidates": [],
    }
    docdata: dict[str, Any] | None = None
    try:
        docdata = extract_source(paper)
    except ExtractionIssue as exc:
        meta["extraction_status"] = exc.status
        meta["reason"] = exc.reason
        meta["warnings"].append(exc.reason)
    except Exception as exc:
        meta["extraction_status"] = "unreadable"
        meta["reason"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        meta["warnings"].append(meta["reason"])

    source_info = {"file_name": paper.name, "suffix": paper.suffix.lower(), "bytes": paper.stat().st_size,
                   "sha256": sha256_file(paper)}
    meta["source"] = source_info

    if docdata is not None:
        pages = docdata["pages"]
        pdf_mode = paper.suffix.lower() == ".pdf"
        width = max(3, len(str(max(1, len(pages)))))
        blocks_out: list[dict[str, Any]] = []
        total_chars = 0
        sparse_pages: list[int] = []
        page_text: list[str] = []
        order = 0
        for page in pages:
            num = page.get("number")
            label = page.get("label")
            page_chars = 0
            lines: list[str] = []
            if pdf_mode and num is not None:
                lines.append(f"=== PDF page {num} | printed label: {label} ===")
            else:
                lines.append("=== Document blocks | no reliable page number: cite anchor + locator ===")
            for j, raw_b in enumerate(page.get("blocks", []), 1):
                text = tidy(raw_b.get("text", ""))
                if not text:
                    continue
                order += 1
                if pdf_mode and num is not None:
                    anchor = f"p{num:0{width}d}-b{j:02d}"
                    locator = f"PDF page {num}, block {j}"
                    if label is not None and str(label) != str(num):
                        locator += f", printed label {label}"
                else:
                    anchor = f"b{order:04d}"
                    locator = raw_b.get("locator") or f"extracted text block {order}"
                page_chars += len(compact(text))
                rec = {"anchor": anchor, "page": num if pdf_mode else None, "page_label": label,
                       "locator": locator, "order": order, "kind": raw_b.get("kind", "text"),
                       "bbox": raw_b.get("bbox"), "char_count": len(text), "text": text}
                blocks_out.append(rec)
                lines.append(f"<<<ANCHOR {anchor} | {locator}>>>")
                lines.append(text)
                lines.append("")
            total_chars += page_chars
            if pdf_mode and page_chars < 40:
                sparse_pages.append(int(num))
            page_text.append("\n".join(lines).rstrip() + "\n")

        page_count = len(pages) if pdf_mode else 0
        if not blocks_out or total_chars < 80:
            status = "needs_ocr"
            meta["warnings"].append("Very little or no extractable text. A scanned/image PDF needs OCR or a rendered-page workflow; no content was guessed.")
        elif pdf_mode and sparse_pages and (len(sparse_pages) >= max(1, int(page_count * 0.6))):
            status = "needs_ocr"
            meta["warnings"].append(f"Sparse/empty text on PDF pages {sparse_pages}; OCR or manual visual reading is required for those pages.")
        elif sparse_pages:
            status = "partial_text"
            meta["warnings"].append(f"Short or empty extracted text on PDF pages {sparse_pages}; check whether they contain figures, formulas, or scans.")
        else:
            status = "ok"

        if pdf_mode and page_count == 0:
            status = "needs_ocr"
            meta["warnings"].append("No PDF pages were read.")

        pages_dir = out / "pages"
        if pages_dir.exists():
            shutil.rmtree(pages_dir)
        pages_dir.mkdir(parents=True, exist_ok=True)
        if pdf_mode:
            for i, txt in enumerate(page_text, 1):
                write_text(pages_dir / f"page-{i:0{width}d}.txt", txt)
        else:
            write_text(pages_dir / "document.txt", "\n".join(t.rstrip() for t in page_text) + "\n")
        with (out / "blocks.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
            for rec in blocks_out:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        candidates = find_outline(blocks_out, docdata.get("toc", []))
        write_json(out / "outline_candidates.json", candidates)
        meta.update({
            "extraction_status": status,
            "extractor": docdata.get("extractor"),
            "metadata_hints": docdata.get("metadata", {}),
            "page_count": page_count,
            "block_count": len(blocks_out),
            "total_extractable_nonspace_chars": total_chars,
            "sparse_pages": sparse_pages,
            "layout_hints": docdata.get("layout_hints", []),
            "toc_candidates": candidates,
            "elapsed_s": round(time.time() - t0, 3),
            "notes": [
                "Outline candidates are hints only; verify headings and order against pages/*.txt or the actual rendered paper.",
                "Page is the 1-based PDF page index; printed label is recorded separately.",
                "Every quote must be copied verbatim from the block with its matching anchor.",
            ],
        })
    else:
        write_json(out / "outline_candidates.json", [])
        write_text(out / "blocks.jsonl", "")
        meta["elapsed_s"] = round(time.time() - t0, 3)

    write_json(out / "manifest.json", meta)
    print(json.dumps({
        "status": meta["extraction_status"], "case_id": case_id, "source_file": paper.name,
        "extractor": meta.get("extractor"), "page_count": meta.get("page_count"),
        "block_count": meta.get("block_count"), "toc_candidates": len(meta.get("toc_candidates", [])),
        "warnings": meta.get("warnings", []), "manifest": str(out / "manifest.json"),
        "pages_dir": str(out / "pages") if docdata is not None else None,
        "next": "Read manifest.json, outline_candidates.json, then the actual pages; do not treat candidates as verified headings.",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    raise SystemExit(main())
