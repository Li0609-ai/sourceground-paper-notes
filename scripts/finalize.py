#!/usr/bin/env python3
"""SourceGround finalize: validate evidence anchors, enrich IDs, render notes.

This script does not write paper content. The calling agent authors note_draft.json
after reading the actual paper. Here we only:
  1. check every quote against the extracted block at its declared anchor;
  2. validate statuses, evidence references, section coverage, and case_id;
  3. assign deterministic claim IDs when absent;
  4. write result.json, human-readable notes.md, and validation_report.json.

An error means the draft must be fixed. A refused/unreadable/partial result with
an honest reason can still be structurally valid.
"""
from __future__ import annotations

import argparse
import copy
import datetime as _dt
import json
import re
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Iterable

VERSION = "1.3.0"
NOTES_SCHEMA = "sourceground.notes/1.0"
VALIDATION_SCHEMA = "sourceground.validation/1.0"
RUN_STATUSES = {"success", "partial", "unreadable", "refused", "error"}
CLAIM_STATUSES = {"reported", "derived", "appraisal", "uncertain", "conflict", "not_reported", "not_applicable"}
NEEDS_EVIDENCE = {"reported", "derived", "appraisal", "uncertain", "conflict"}
DIMENSIONS = [
    ("research_question", "RQ", "研究问题"),
    ("data_and_materials", "DAT", "数据与材料"),
    ("methods_and_conditions", "MET", "方法与条件"),
    ("main_results", "RES", "主要结果"),
    ("conclusions", "CON", "结论"),
    ("limitations", "LIM", "局限与边界"),
]
FACET_LABELS = {
    "purpose": "目的 / 问题",
    "data_and_materials": "数据与材料",
    "methods_and_conditions": "方法与条件",
    "results": "结果",
    "conclusions": "结论",
    "limitations": "局限",
    "other": "其他",
}
FACET_CODES = {
    "purpose": "PUR", "data_and_materials": "DAT", "methods_and_conditions": "MET",
    "results": "RES", "conclusions": "CON", "limitations": "LIM", "other": "OTH",
}


def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def norm_match(s: str) -> str:
    """Whitespace/case/ligature/hyphenation-tolerant matching, never semantic matching."""
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "")
    s = re.sub(r"-\s*\n\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.casefold()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def write_json(path: Path, obj: Any) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def load_pack(pack_dir: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    manifest = load_json(pack_dir / "manifest.json")
    blocks: dict[str, dict[str, Any]] = {}
    with (pack_dir / "blocks.jsonl").open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            anchor = rec.get("anchor")
            if anchor:
                blocks[str(anchor)] = rec
    return manifest, blocks


def detect_case_id(case: dict[str, Any]) -> str | None:
    for key in ("case_id", "caseId", "id", "input_id"):
        val = case.get(key)
        if isinstance(val, (str, int)) and str(val).strip():
            return str(val).strip()
    return None


def walk_dicts(obj: Any, path: str = "$") -> Iterable[tuple[str, dict[str, Any]]]:
    if isinstance(obj, dict):
        yield path, obj
        for key, val in obj.items():
            yield from walk_dicts(val, f"{path}.{key}")
    elif isinstance(obj, list):
        for i, val in enumerate(obj):
            yield from walk_dicts(val, f"{path}[{i}]")


def _claim_obj(item: Any) -> bool:
    return isinstance(item, dict) and isinstance(item.get("text"), str) and (
        "evidence_ids" in item or "status" in item or "id" in item
    )


class ClaimIds:
    def __init__(self, errors: list[str]):
        self.used: set[str] = set()
        self.errors = errors

    def assign(self, claim: dict[str, Any], wanted: str, path: str) -> None:
        cid = claim.get("id")
        if not isinstance(cid, str) or not cid.strip():
            cid = wanted
            n = 2
            while cid in self.used:
                cid = f"{wanted}-{n}"
                n += 1
            claim["id"] = cid
        cid = str(cid).strip()
        if cid in self.used:
            self.errors.append(f"{path}: duplicate claim id {cid!r}")
        self.used.add(cid)


def normalize_draft(draft: dict[str, Any], errors: list[str], warnings: list[str]) -> dict[str, Any]:
    out = copy.deepcopy(draft)
    out.pop("quality_checks", None)
    out["schema_version"] = NOTES_SCHEMA
    ids = ClaimIds(errors)

    for key, short, _ in DIMENSIONS:
        arr = out.get(key)
        if arr is None:
            out[key] = []
            arr = out[key]
        if not isinstance(arr, list):
            errors.append(f"$.{key}: must be a list of claim objects")
            continue
        for i, claim in enumerate(arr, 1):
            if not isinstance(claim, dict):
                errors.append(f"$.{key}[{i-1}]: must be a claim object, got {type(claim).__name__}")
                continue
            ids.assign(claim, f"{short}{i:02d}", f"$.{key}[{i-1}]")

    sections = out.get("sections")
    if sections is None:
        out["sections"] = []
        sections = out["sections"]
    if not isinstance(sections, list):
        errors.append("$.sections: must be a list")
        sections = []
    sec_ids: set[str] = set()
    for i, sec in enumerate(sections, 1):
        if not isinstance(sec, dict):
            errors.append(f"$.sections[{i-1}]: must be an object")
            continue
        sid = sec.get("id")
        if not isinstance(sid, str) or not sid.strip():
            sid = f"S{i:02d}"
            sec["id"] = sid
        if sid in sec_ids:
            errors.append(f"$.sections[{i-1}]: duplicate section id {sid!r}")
        sec_ids.add(sid)
        sec["order"] = i
        summary = sec.get("summary")
        if not isinstance(summary, list):
            errors.append(f"$.sections[{i-1}].summary: must be a list of claim objects")
        else:
            for j, claim in enumerate(summary, 1):
                if not isinstance(claim, dict):
                    errors.append(f"$.sections[{i-1}].summary[{j-1}]: must be a claim object")
                    continue
                ids.assign(claim, f"{sid}-SUM{j:02d}", f"$.sections[{i-1}].summary[{j-1}]")
        facets = sec.get("facets")
        if facets is not None:
            if not isinstance(facets, dict):
                errors.append(f"$.sections[{i-1}].facets: must be an object mapping facet name to a claim list")
            else:
                for fname, arr in facets.items():
                    if not isinstance(arr, list):
                        errors.append(f"$.sections[{i-1}].facets.{fname}: must be a list")
                        continue
                    code = FACET_CODES.get(fname, re.sub(r"[^A-Za-z0-9]", "", fname).upper()[:3] or "FAC")
                    for j, claim in enumerate(arr, 1):
                        if not isinstance(claim, dict):
                            errors.append(f"$.sections[{i-1}].facets.{fname}[{j-1}]: must be a claim object")
                            continue
                        ids.assign(claim, f"{sid}-{code}{j:02d}", f"$.sections[{i-1}].facets.{fname}[{j-1}]")

    for key, prefix in (("direct_answers", "DA"), ("knowledge_points", "K"), ("uncertainties", "U")):
        arr = out.get(key)
        if arr is None:
            out[key] = []
        elif not isinstance(arr, list):
            errors.append(f"$.{key}: must be a list")
    if out.get("evidence") is None:
        out["evidence"] = []

    da = out.get("direct_answers")
    if isinstance(da, list):
        for i, item in enumerate(da, 1):
            if not isinstance(item, dict):
                errors.append(f"$.direct_answers[{i-1}]: must be a claim object")
                continue
            ids.assign(item, f"DA{i:02d}", f"$.direct_answers[{i-1}]")
    for key, prefix in (("knowledge_points", "K"), ("uncertainties", "U")):
        arr = out.get(key)
        if isinstance(arr, list):
            for i, item in enumerate(arr, 1):
                if not isinstance(item, dict):
                    errors.append(f"$.{key}[{i-1}]: must be an object")
                    continue
                if not isinstance(item.get("id"), str) or not item.get("id", "").strip():
                    item["id"] = f"{prefix}{i:03d}"

    if out.get("paper_card") is None:
        out["paper_card"] = {}
    if not isinstance(out.get("paper_card"), dict):
        errors.append("$.paper_card: must be an object")
    if not isinstance(out.get("contract_outputs"), dict):
        if out.get("contract_outputs") is None:
            out["contract_outputs"] = {}
        else:
            errors.append("$.contract_outputs: must be an object")
    logs = out.get("change_log")
    if logs is None:
        out["change_log"] = []
    elif not isinstance(logs, list):
        errors.append("$.change_log: must be a list")
        out["change_log"] = []
    return out


def validate_evidence(out: dict[str, Any], blocks: dict[str, dict[str, Any]],
                      errors: list[str], warnings: list[str]) -> tuple[dict[str, dict[str, Any]], set[str]]:
    raw = out.get("evidence")
    if not isinstance(raw, list):
        errors.append("$.evidence: must be a list")
        return {}, set()
    by_id: dict[str, dict[str, Any]] = {}
    referenced: set[str] = set()
    for i, ev in enumerate(raw):
        path = f"$.evidence[{i}]"
        if not isinstance(ev, dict):
            errors.append(f"{path}: must be an object")
            continue
        eid = ev.get("id")
        if not isinstance(eid, str) or not eid.strip():
            errors.append(f"{path}.id: non-empty string required")
            ev["_invalid_id"] = True
            continue
        eid = eid.strip()
        ev["id"] = eid
        if eid in by_id:
            errors.append(f"{path}.id: duplicate evidence id {eid!r}")
            continue
        by_id[eid] = ev
        anchor = ev.get("anchor")
        block = blocks.get(str(anchor)) if anchor is not None else None
        if block is None:
            errors.append(f"{path}.anchor: {anchor!r} is not an anchor in the pack; use an actual <<<ANCHOR ...>>> id")
            ev["verification"] = "anchor_missing"
            continue
        ev["page"] = block.get("page")
        ev["locator"] = block.get("locator")
        if block.get("page_label") not in (None, ""):
            ev["page_label"] = block.get("page_label")
        if ev.get("page") is None and block.get("page") is not None:
            ev["page"] = block.get("page")
        ev.setdefault("kind", "text")
        quote = ev.get("quote")
        if not isinstance(quote, str) or not quote.strip():
            if ev.get("human_check") is True and ev.get("kind") in {"figure", "formula", "table", "visual"}:
                ev["verification"] = "unverified_visual"
                warnings.append(f"{path} ({eid}): visual/formula evidence has no text quote; explicitly marked human_check=true and not counted as verified.")
            else:
                errors.append(f"{path}.quote: non-empty verbatim quote required (only explicitly unclear figure/formula evidence may use human_check=true with an empty quote)")
                ev["verification"] = "quote_missing"
            continue
        nq = norm_match(quote)
        if len(nq) < 3:
            errors.append(f"{path}.quote: quote is too short to be a meaningful anchor ({len(nq)} normalized chars)")
            ev["verification"] = "quote_too_short"
            continue
        hay = norm_match(str(block.get("text", "")))
        if nq in hay:
            ev["verification"] = "quote_matched"
            continue
        elsewhere: list[str] = []
        if len(nq) >= 6:
            for a, b in blocks.items():
                if a != anchor and nq in norm_match(str(b.get("text", ""))):
                    elsewhere.append(a)
                    if len(elsewhere) >= 5:
                        break
        hint = f"; the normalized quote occurs under {elsewhere}, so change the anchor" if elsewhere else "; check wording, elisions, or anchor block"
        errors.append(f"{path} ({eid}): quote does not occur in block {anchor}{hint}")
        ev["verification"] = "quote_mismatch"
    for path, d in walk_dicts(out):
        if path.startswith("$.evidence[") or path == "$.quality_checks":
            continue
        if "evidence_ids" not in d:
            continue
        ids = d.get("evidence_ids")
        if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids):
            errors.append(f"{path}.evidence_ids: must be a list of evidence id strings")
            continue
        if len(ids) != len(set(ids)):
            warnings.append(f"{path}.evidence_ids: duplicate references removed conceptually; avoid duplicates")
        for eid in ids:
            if eid not in by_id:
                errors.append(f"{path}.evidence_ids: unknown evidence id {eid!r}")
            else:
                referenced.add(eid)
        status = d.get("status", "reported")
        is_claim = _claim_obj(d)
        is_uncertainty = path.startswith("$.uncertainties[")
        is_card = path == "$.paper_card"
        if not ids and not is_card and not is_uncertainty and status not in {"not_reported", "not_applicable"}:
            errors.append(f"{path}.evidence_ids: at least one evidence id is required for status {status!r}")
    orphans = sorted(set(by_id) - referenced)
    if orphans:
        warnings.append("Evidence entries not referenced by any note: " + ", ".join(orphans))
    return by_id, referenced


def validate_claims(out: dict[str, Any], by_id: dict[str, dict[str, Any]], blocks: dict[str, dict[str, Any]],
                    manifest: dict[str, Any], case: dict[str, Any] | None,
                    errors: list[str], warnings: list[str]) -> dict[str, Any]:
    status = out.get("status")
    if status not in RUN_STATUSES:
        errors.append("$.status: must be one of " + ", ".join(sorted(RUN_STATUSES)))
    if not isinstance(out.get("case_id"), str) or not out.get("case_id", "").strip():
        errors.append("$.case_id: non-empty input identifier required")
    if case is not None:
        expected = detect_case_id(case)
        if expected and out.get("case_id") != expected:
            errors.append(f"$.case_id: {out.get('case_id')!r} does not match case.json identifier {expected!r}")
    if not isinstance(out.get("status_reason"), str) or not out.get("status_reason", "").strip():
        errors.append("$.status_reason: state why this run has that status")

    # Claim objects are any dict with text + evidence_ids/status/id. Validate every
    # occurrence recursively, including direct_answers and contract-specific extras.
    for path, d in walk_dicts(out):
        if path.startswith("$.evidence[") or path == "$.quality_checks":
            continue
        if not _claim_obj(d):
            continue
        text = d.get("text")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{path}.text: non-empty claim text required")
        claim_status = d.get("status", "reported")
        if claim_status not in CLAIM_STATUSES:
            errors.append(f"{path}.status: invalid {claim_status!r}; allowed: {', '.join(sorted(CLAIM_STATUSES))}")
            continue
        ids = d.get("evidence_ids")
        if claim_status in NEEDS_EVIDENCE and (not isinstance(ids, list) or not ids):
            errors.append(f"{path}: status {claim_status!r} requires >=1 evidence id")
        if claim_status == "derived" and not str(d.get("derivation", "")).strip():
            errors.append(f"{path}.derivation: a derived claim must state the reasoning/combination used")
        if claim_status == "not_reported" and not str(d.get("search_scope", "")).strip():
            errors.append(f"{path}.search_scope: say which sections/pages/anchors were searched before declaring not reported")

    # Paper card: metadata needs provenance when the run claims success.
    card = out.get("paper_card", {})
    if isinstance(card, dict) and status == "success":
        cids = card.get("evidence_ids")
        if not isinstance(cids, list) or not cids:
            errors.append("$.paper_card.evidence_ids: success requires provenance for bibliographic metadata")
    if isinstance(card, dict) and not any(card.get(k) for k in ("title", "authors", "year", "venue", "doi", "study_type")):
        warnings.append("$.paper_card: no bibliographic fields filled; use null plus missing_fields when not reported")

    dim_counts: dict[str, int] = {}
    for key, _, _ in DIMENSIONS:
        arr = out.get(key, [])
        dim_counts[key] = len(arr) if isinstance(arr, list) else 0
        if status == "success" and not dim_counts[key]:
            errors.append(f"$.{key}: success requires at least one explicit claim (or a clearly justified not_reported/not_applicable claim)")

    sections = out.get("sections", [])
    if status == "success" and (not isinstance(sections, list) or not sections):
        errors.append("$.sections: success requires section-aligned notes in actual paper order")
    good_sections = [s for s in sections if isinstance(s, dict)] if isinstance(sections, list) else []
    if status == "success" and len(good_sections) < 2:
        warnings.append("Only one section was recorded; check the paper's actual structure and include its main sections in order.")
    for i, sec in enumerate(good_sections):
        path = f"$.sections[{i}]"
        heading = sec.get("heading")
        anchor = sec.get("anchor")
        if not isinstance(heading, str) or not heading.strip():
            errors.append(f"{path}.heading: original section heading required")
        if not isinstance(anchor, str) or anchor not in blocks:
            errors.append(f"{path}.anchor: must be the block anchor where the heading starts")
            continue
        block = blocks[anchor]
        sec["page"] = block.get("page")
        sec["locator"] = block.get("locator")
        kind = sec.get("heading_kind", "original")
        if kind not in {"original", "reader_added"}:
            errors.append(f"{path}.heading_kind: use 'original' or 'reader_added'")
        if kind == "original" and isinstance(heading, str):
            h = norm_match(re.sub(r"^\s*#{1,6}\s+", "", heading.strip()).strip("*_` "))
            btxt = str(block.get("text", ""))
            hay = norm_match(re.sub(r"^\s*#{1,6}\s+", "", btxt.strip()).strip("*_` "))
            if h and h not in hay:
                errors.append(f"{path}.heading: {heading!r} is not text of block {anchor}; quote the actual heading or mark clearly reader_added")
        if not isinstance(sec.get("summary"), list) or not sec.get("summary"):
            errors.append(f"{path}.summary: at least one evidence-linked section summary claim required")
    if good_sections:
        ids = [s.get("id") for s in good_sections]
        if len(ids) != len(set(ids)):
            errors.append("$.sections: section ids must be unique")

    kps = out.get("knowledge_points", [])
    if isinstance(kps, list):
        seen_terms: dict[str, str] = {}
        for i, kp in enumerate(kps):
            if not isinstance(kp, dict):
                continue
            path = f"$.knowledge_points[{i}]"
            term = kp.get("term")
            definition = kp.get("definition")
            if not isinstance(term, str) or not term.strip():
                errors.append(f"{path}.term: non-empty term required")
            if not isinstance(definition, str) or not definition.strip():
                errors.append(f"{path}.definition: non-empty definition required")
            if isinstance(term, str):
                key = term.casefold().strip()
                if key in seen_terms:
                    warnings.append(f"{path}.term duplicates {seen_terms[key]!r}; merge or disambiguate")
                seen_terms[key] = term
            if not isinstance(kp.get("evidence_ids"), list) or not kp.get("evidence_ids"):
                errors.append(f"{path}.evidence_ids: knowledge point needs source evidence")
            sid = kp.get("section_id")
            if sid and sid not in {s.get("id") for s in good_sections}:
                errors.append(f"{path}.section_id: unknown section id {sid!r}")

    for i, unc in enumerate(out.get("uncertainties", []) if isinstance(out.get("uncertainties"), list) else []):
        if not isinstance(unc, dict):
            continue
        path = f"$.uncertainties[{i}]"
        typ = unc.get("type")
        if typ not in {"not_reported", "ambiguity", "conflict", "extraction", "scope", "limitation", "other"}:
            errors.append(f"{path}.type: invalid uncertainty type {typ!r}")
        if not str(unc.get("description", "")).strip():
            errors.append(f"{path}.description: non-empty description required")
        if typ != "not_reported" and not unc.get("evidence_ids"):
            warnings.append(f"{path}: uncertainty has no evidence_ids; link an anchor when the issue is observable")

    if status == "success":
        required_top = {"research_question", "data_and_materials", "methods_and_conditions",
                        "main_results", "conclusions", "limitations"}
        # All keys exist after normalization; empty lists from missing keys are handled above.
        if not isinstance(out.get("evidence"), list) or not any(
            isinstance(e, dict) and e.get("verification") == "quote_matched" for e in out.get("evidence", [])
        ):
            errors.append("$.evidence: success requires at least one verbatim, block-matched quote")
        cov = out.get("coverage")
        if not isinstance(cov, dict):
            errors.append("$.coverage: success requires a reading coverage record")
        else:
            if cov.get("full_text_read") is not True:
                errors.append("$.coverage.full_text_read must be true for success; otherwise return partial")
            unresolved = cov.get("unread_or_unreadable_blocks")
            if unresolved not in (None, []) and not isinstance(unresolved, (list, str)):
                errors.append("$.coverage.unread_or_unreadable_blocks: use a list or a short string")
            if isinstance(unresolved, list) and unresolved:
                errors.append("$.coverage.unread_or_unreadable_blocks: non-empty means content was not read; return partial, not success")
        if manifest.get("extraction_status") not in {"ok", "partial_text"}:
            errors.append(f"$.status: extraction_status is {manifest.get('extraction_status')!r}; do not claim success without readable text")
        if manifest.get("extraction_status") == "partial_text":
            warnings.append("Pack reported partial_text (sparse pages). Confirm those pages visually/OCR; if unresolved, the run should be partial.")

    return {
        "dimension_claim_counts": dim_counts,
        "section_count": len(good_sections),
        "knowledge_point_count": len(kps) if isinstance(kps, list) else 0,
        "uncertainty_count": len(out.get("uncertainties", [])) if isinstance(out.get("uncertainties"), list) else 0,
        "claim_count": sum(1 for p, d in walk_dicts(out) if _claim_obj(d) and not p.startswith("$.evidence[")),
    }


def md_inline(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        value = "; ".join(str(x) for x in value)
    s = str(value).replace("\r\n", "\n").replace("\r", "\n")
    return s.replace("|", "\\|").replace("\n", "<br>")


def refs_text(claim: dict[str, Any]) -> str:
    ids = claim.get("evidence_ids", [])
    return "〔证据：" + ", ".join(str(x) for x in ids) + "〕" if ids else "〔无直接引文证据〕"


def render_claim(claim: dict[str, Any]) -> str:
    cid = claim.get("id", "?")
    status = claim.get("status", "reported")
    text = str(claim.get("text", "")).strip().replace("\n", " ")
    line = f"- **{cid}** `{status}` — {text} {refs_text(claim)}"
    extras: list[str] = []
    if claim.get("derivation"):
        extras.append("推断/组合：" + str(claim.get("derivation")))
    if claim.get("search_scope"):
        extras.append("检索/判断范围：" + str(claim.get("search_scope")))
    if claim.get("qualifier"):
        extras.append("限定：" + str(claim.get("qualifier")))
    if extras:
        line += "  \n  " + "；".join(extras)
    return line


def render_claims(claims: Any) -> list[str]:
    if not isinstance(claims, list):
        return []
    return [render_claim(c) for c in claims if isinstance(c, dict)]


def render_notes(result: dict[str, Any], report: dict[str, Any]) -> str:
    card = result.get("paper_card", {}) if isinstance(result.get("paper_card"), dict) else {}
    title = card.get("title") or result.get("case_id", "未命名案例")
    lines: list[str] = [f"# 文献结构化阅读笔记 — {md_inline(title)}", ""]
    lines += [
        f"> **运行状态：** `{result.get('status')}` — {result.get('status_reason', '')}",
        f"> **输入 case_id：** `{result.get('case_id')}`  ",
        f"> **笔记 schema：** `{result.get('schema_version')}` · **生成器：** SourceGround `{VERSION}`",
        "> 本文件由结构化结果渲染。原文短引用于核对；“推断/评价/未报告”不是作者事实陈述。",
        "",
        "## 0. 论文卡片与证据说明",
        "",
        "| 字段 | 内容 |",
        "|---|---|",
    ]
    fields = [("title", "标题"), ("authors", "作者"), ("year", "年份"), ("venue", "场所/期刊"),
              ("doi", "DOI"), ("study_type", "研究类型")]
    for key, label in fields:
        if key in card:
            val = card.get(key)
            if val is None or val == "" or val == []:
                val = "未报告（见 missing_fields）"
            lines.append(f"| {label} | {md_inline(val)} |")
    card_ids = card.get("evidence_ids", [])
    lines.append(f"| 元数据证据 | {md_inline(', '.join(str(x) for x in card_ids) if isinstance(card_ids, list) else card_ids)} |")
    missing = card.get("missing_fields")
    if missing:
        lines.append(f"| 缺失字段 | {md_inline(missing)} |")
    lines += ["", f"**来源文件：** `{report.get('source', {}).get('file_name')}` · SHA-256 `{report.get('source', {}).get('sha256')}`", ""]

    answers = result.get("direct_answers", [])
    if isinstance(answers, list) and answers:
        lines += ["## 1. 对任务问题的直接回答", ""]
        for c in answers:
            if not isinstance(c, dict):
                continue
            if c.get("question"):
                lines += [f"**问题：** {c.get('question')}", ""]
            lines.append(render_claim(c))
            lines.append("")

    lines += ["## 2. 六个核心字段", ""]
    for key, _, label in DIMENSIONS:
        arr = result.get(key, [])
        lines += [f"### {label}", ""]
        rendered = render_claims(arr)
        lines += rendered if rendered else ["- 本次运行未形成该字段；请查看运行状态、局限与不确定性。"]
        lines.append("")

    lines += ["## 3. 按论文原有章节的阅读笔记", ""]
    sections = result.get("sections", [])
    if isinstance(sections, list) and sections:
        for sec in sections:
            if not isinstance(sec, dict):
                continue
            order = sec.get("order", "?")
            sid = sec.get("id", "?")
            heading = sec.get("heading", "")
            lines += [f"### {order}. {heading}  `{sid}`", ""]
            loc = f"锚点 `{sec.get('anchor')}`"
            if sec.get("page") is not None:
                loc += f" · PDF 第 {sec.get('page')} 页"
            if sec.get("locator"):
                loc += f" · {sec.get('locator')}"
            if sec.get("heading_kind"):
                loc += f" · 标题类型 `{sec.get('heading_kind')}`"
            lines += [loc, "", "**本节要点**", ""]
            lines += render_claims(sec.get("summary"))
            facets = sec.get("facets", {})
            if isinstance(facets, dict):
                for fname, arr in facets.items():
                    rendered = render_claims(arr)
                    if rendered:
                        lines += ["", f"**{FACET_LABELS.get(fname, fname)}**", ""] + rendered
            if sec.get("reusable_note"):
                lines += ["", f"**复用提示：** {sec.get('reusable_note')}"]
            if sec.get("transition"):
                lines += ["", f"**承接关系：** {sec.get('transition')}"]
            lines.append("")
    else:
        lines += ["- 本次运行未生成章节笔记（见状态与原因）。", ""]

    kps = result.get("knowledge_points", [])
    lines += ["## 4. 可检索知识点", ""]
    if isinstance(kps, list) and kps:
        lines += ["| ID | 术语/概念 | 释义 | 别名 | 类型 | 证据 |", "|---|---|---|---|---|---|"]
        for kp in kps:
            if not isinstance(kp, dict):
                continue
            lines.append("| " + " | ".join([
                md_inline(kp.get("id")), md_inline(kp.get("term")), md_inline(kp.get("definition")),
                md_inline(kp.get("aliases", [])), md_inline(kp.get("kind", "")),
                md_inline(", ".join(str(x) for x in kp.get("evidence_ids", []))),
            ]) + " |")
    else:
        lines.append("- 未另列知识点；结构化字段与章节笔记仍可按术语全文检索。")
    lines.append("")

    uncertain = result.get("uncertainties", [])
    lines += ["## 5. 不确定、冲突与未报告", ""]
    if isinstance(uncertain, list) and uncertain:
        for u in uncertain:
            if not isinstance(u, dict):
                continue
            parts = [f"- **{u.get('id', '?')}** `{u.get('type', 'other')}` — {u.get('description', '')}"]
            if u.get("impact"):
                parts.append("影响：" + str(u.get("impact")))
            ids = u.get("evidence_ids", [])
            if ids:
                parts.append("相关证据：" + ", ".join(str(x) for x in ids))
            if u.get("needs_human") is True:
                parts.append("建议人工复核")
            lines.append(" | ".join(parts))
    else:
        lines.append("- 本次运行未登记其他不确定性；所有 `not_reported` 主张仍须阅读其检索范围。")
    lines.append("")

    lines += ["## 6. 证据账本（原文回链）", "",
              "`quote_matched` 表示短引经规范化（空白、大小写、连字符、兼容字符）后确实出现在指定原文块；它不代替对语义、语境和图表含义的学术判断。", ""]
    evs = result.get("evidence", [])
    if isinstance(evs, list) and evs:
        lines += ["| ID | 核验 | 锚点 | PDF 页/定位 | 类型 | 原文短引（verbatim） |", "|---|---|---|---|---|---|"]
        for ev in evs:
            if not isinstance(ev, dict):
                continue
            quote = ev.get("quote")
            if quote is None or quote == "":
                quote = "（无文本短引；仅标记为待人工查看的图/表/公式观察）"
            lines.append("| " + " | ".join([
                md_inline(ev.get("id")), md_inline(ev.get("verification", "未核验")),
                md_inline(ev.get("anchor")), md_inline(ev.get("locator")),
                md_inline(ev.get("kind", "text")), md_inline(quote),
            ]) + " |")
    else:
        lines.append("- 没有可核验的原文证据；本次运行不能作为成功的论文笔记。")
    lines.append("")

    qc = result.get("quality_checks", {})
    lines += ["## 7. 自动核验与维护记录", "",
              f"- 结构核验通过：`{report.get('valid')}`；错误 {len(report.get('errors', []))} 项，警告 {len(report.get('warnings', []))} 项。",
              f"- 原文短引核验：{qc.get('evidence_checks', {}).get('quote_matched', 0)} 条匹配；"
              f"{qc.get('evidence_checks', {}).get('unverified_visual', 0)} 条为待人工查看的视觉/公式证据。",
              "- 自动核验仅证明定位与字面匹配，不证明解释、统计推断或外部真实性；本笔记不声称已有基准得分。", ""]
    logs = result.get("change_log", [])
    if isinstance(logs, list) and logs:
        lines += ["### 变更记录", ""]
        for entry in logs:
            if isinstance(entry, dict):
                lines.append(f"- `{entry.get('at', '')}` — {entry.get('change', '')}")
            else:
                lines.append(f"- {entry}")
        lines.append("")
    lines += ["---", "*SourceGround · 源证笔记 · 证据优先，结构随原文，未报告不写成事实。*", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate SourceGround note draft and render submission artifacts.")
    ap.add_argument("--draft", required=True, help="agent-authored note_draft.json")
    ap.add_argument("--pack", required=True, help="pack dir from prepare_pack.py")
    ap.add_argument("--out", required=True, help="/app/output")
    ap.add_argument("--case", help="actual /input/case.json for case_id/contract verification")
    ap.add_argument("--version", action="store_true")
    args = ap.parse_args(argv)
    if args.version:
        print(VERSION)
        return 0

    t0 = time.time()
    draft_path = Path(args.draft)
    pack_dir = Path(args.pack)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    warnings: list[str] = []
    manifest: dict[str, Any] = {}
    blocks: dict[str, dict[str, Any]] = {}
    case: dict[str, Any] | None = None
    draft: Any = None
    try:
        manifest, blocks = load_pack(pack_dir)
    except Exception as exc:
        errors.append(f"pack could not be loaded: {type(exc).__name__}: {exc}")
    if args.case:
        try:
            loaded = load_json(Path(args.case))
            if isinstance(loaded, dict):
                case = loaded
            else:
                errors.append("--case file is not a JSON object")
        except Exception as exc:
            errors.append(f"case.json could not be loaded: {type(exc).__name__}: {exc}")
    try:
        draft = load_json(draft_path)
        if not isinstance(draft, dict):
            errors.append("draft root must be a JSON object")
            draft = None
    except Exception as exc:
        errors.append(f"draft could not be loaded: {type(exc).__name__}: {exc}")

    out: dict[str, Any] = {}
    if draft is not None:
        out = normalize_draft(draft, errors, warnings)
        by_id, _ = validate_evidence(out, blocks, errors, warnings)
        stats = validate_claims(out, by_id, blocks, manifest, case, errors, warnings)
    else:
        stats = {"dimension_claim_counts": {}, "section_count": 0, "knowledge_point_count": 0,
                 "uncertainty_count": 0, "claim_count": 0}

    ev_list = out.get("evidence", []) if isinstance(out, dict) else []
    counts = {
        "evidence_total": len(ev_list) if isinstance(ev_list, list) else 0,
        "quote_matched": sum(1 for e in ev_list if isinstance(e, dict) and e.get("verification") == "quote_matched"),
        "unverified_visual": sum(1 for e in ev_list if isinstance(e, dict) and e.get("verification") == "unverified_visual"),
        "anchor_missing": sum(1 for e in ev_list if isinstance(e, dict) and e.get("verification") == "anchor_missing"),
        "quote_mismatch": sum(1 for e in ev_list if isinstance(e, dict) and e.get("verification") == "quote_mismatch"),
    }
    report: dict[str, Any] = {
        "schema": VALIDATION_SCHEMA, "validator_version": VERSION, "valid": len(errors) == 0,
        "status": out.get("status") if isinstance(out, dict) else None,
        "case_id": out.get("case_id") if isinstance(out, dict) else None,
        "source": manifest.get("source"), "extraction_status": manifest.get("extraction_status"),
        "pack_schema": manifest.get("schema"), "case_contract_present": bool(case and ("output_contract" in case)),
        "checks": counts, "stats": stats, "errors": errors, "warnings": warnings,
        "scope_limit": "Automated checks establish anchor existence and normalized quote containment, not semantic entailment, statistics, or peer-review validity. Check notes.md and rendered figures/formulas manually.",
        "elapsed_s": round(time.time() - t0, 3),
    }

    if errors or not isinstance(out, dict) or not out:
        for stale in ("result.json", "notes.md"):
            try:
                (out_dir / stale).unlink()
            except FileNotFoundError:
                pass
        report["valid"] = False
        write_json(out_dir / "validation_report.json", report)
        print(json.dumps({"valid": False, "errors": errors, "warnings": warnings,
                          "counts": counts, "report": str(out_dir / "validation_report.json")},
                         ensure_ascii=False, indent=2))
        return 1

    auto_at = utc_now()
    logs = out.get("change_log", [])
    if not isinstance(logs, list):
        logs = []
    logs.append({
        "at": auto_at,
        "change": f"finalize.py {VERSION}: validated {counts['quote_matched']} verbatim quote(s); enriched evidence locators and claim IDs; rendered result.json/notes.md/validation_report.json.",
    })
    out["change_log"] = logs
    out["quality_checks"] = {
        "validator": f"sourceground.finalize {VERSION}", "validation_passed": True,
        "errors": [], "warnings": warnings, "evidence_checks": counts,
        "case_contract_present_in_input": report["case_contract_present"],
        "semantic_review_required": True,
        "limitations": report["scope_limit"],
        "report_artifact": "validation_report.json",
    }
    # The inserted quality_checks/change_log contain no evidence claims. Re-check
    # references and anchor invariants after enrichment, then write only if clean.
    final_errors: list[str] = []
    final_warnings: list[str] = []
    final_out = normalize_draft(out, final_errors, final_warnings)
    # normalize_draft popped quality_checks; restore the audit after ID pass.
    final_out["quality_checks"] = out["quality_checks"]
    final_out["change_log"] = logs
    if final_errors:
        report["valid"] = False
        report["errors"] = errors + final_errors
        report["warnings"] = warnings + final_warnings
        write_json(out_dir / "validation_report.json", report)
        for stale in ("result.json", "notes.md"):
            try:
                (out_dir / stale).unlink()
            except FileNotFoundError:
                pass
        print(json.dumps({"valid": False, "errors": report["errors"], "report": str(out_dir / "validation_report.json")},
                         ensure_ascii=False, indent=2))
        return 1

    report["valid"] = True
    report["warnings"] = warnings + final_warnings
    report["artifacts"] = ["result.json", "notes.md", "validation_report.json"]
    write_json(out_dir / "validation_report.json", report)
    write_json(out_dir / "result.json", final_out)
    write_text(out_dir / "notes.md", render_notes(final_out, report))
    print(json.dumps({"valid": True, "status": final_out.get("status"), "case_id": final_out.get("case_id"),
                      "counts": counts, "stats": stats, "warnings": report["warnings"],
                      "artifacts": [str(out_dir / "result.json"), str(out_dir / "notes.md"),
                                    str(out_dir / "validation_report.json")]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    raise SystemExit(main())
