"""Integrity-checked offline ingestion and conservative R3 projection.

This module accepts both historical G04 capture layouts. It never imports the
frozen oracle and never creates bank answers or semantic scores.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def pointer(value: Any, path: tuple[str | int, ...]) -> Any:
    for part in path:
        value = value[part]
    return value


def leaves(value: Any, path: tuple[str | int, ...] = ()):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from leaves(child, path + (str(key),))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from leaves(child, path + (index,))
    else:
        yield path, value


def value_witness(call: dict, path: tuple[str | int, ...]) -> dict:
    value = pointer(call, path)
    escaped = "/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in path)
    return {"pointer": escaped, "value_sha256": sha(canonical(value)),
            "response_sha256": call["response_sha256"]}


def load_capture(path: Path) -> dict:
    """Validate archive integrity and normalize two known capture envelopes."""
    archive_sha = sha(path.read_bytes())
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("capture_crc_failure")
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("capture_duplicate_member")
        for name in names:
            p = PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or "\\" in name or archive.getinfo(name).file_size > 32 * 1024 * 1024:
                raise ValueError("capture_unsafe_or_oversize_member")
        if "MANIFEST_SHA256.txt" not in names:
            raise ValueError("capture_manifest_missing")
        manifest = {}
        for line in archive.read("MANIFEST_SHA256.txt").decode("utf-8-sig").splitlines():
            digest, member = line.split(None, 1)
            member = member.strip()
            if member in manifest or member not in names or sha(archive.read(member)) != digest:
                raise ValueError("capture_manifest_mismatch:" + member)
            manifest[member] = digest
        if set(manifest) != set(names) - {"MANIFEST_SHA256.txt"}:
            raise ValueError("capture_manifest_coverage_mismatch")
        plan = json.loads(archive.read("plan.json"))
        questions = json.loads(archive.read("questions.json"))
        result = json.loads(archive.read("result.json"))
        invocations = [json.loads(row) for row in archive.read("invocations.jsonl").decode("utf-8-sig").splitlines() if row.strip()]
        native_calls = result.get("calls") or (result.get("workflow") or {}).get("results")
        if not isinstance(native_calls, list):
            raise ValueError("capture_native_calls_missing")
        inv_by_id = {x.get("plan_call_id") or x.get("call_id"): x for x in invocations}
        native_by_id = {x.get("plan_call_id") or x.get("call_id"): x for x in native_calls}
        if len(inv_by_id) != len(invocations) or len(native_by_id) != len(native_calls):
            raise ValueError("capture_duplicate_invocation_id")
        if len(invocations) != len(native_calls) or set(inv_by_id) != set(native_by_id):
            raise ValueError("capture_jsonl_result_inventory_mismatch")
        plan_by_id = {x.get("call_id"): x for x in plan.get("calls", [])}
        if len(plan_by_id) != len(plan.get("calls", [])):
            raise ValueError("capture_duplicate_plan_id")
        normalized = []
        seen = set()
        for native in native_calls:
            cid = native.get("plan_call_id") or native.get("call_id")
            if cid not in plan_by_id or cid in seen:
                raise ValueError("capture_call_plan_inventory_mismatch:" + str(cid))
            seen.add(cid)
            invocation = inv_by_id.get(cid)
            for key in ("call_id", "status", "business_status", "response_sha256", "structured_sha256"):
                if invocation.get(key) is not None and native.get(key) is not None and invocation[key] != native[key]:
                    raise ValueError("capture_jsonl_result_mismatch:" + cid + ":" + key)
            planned_questions = plan_by_id[cid].get("question_ids", [])
            reported_questions = native.get("question_ids", invocation.get("question_ids", []))
            if list(reported_questions or []) != list(planned_questions or []):
                raise ValueError("capture_question_mapping_mismatch:" + cid)
            call = dict(native)
            if invocation:
                for key in ("raw_response", "structured", "response_sha256", "structured_sha256", "transport_status", "response_status", "business_status", "status", "attempted", "sources"):
                    if call.get(key) is None and invocation.get(key) is not None:
                        call[key] = invocation[key]
            call["plan_call_id"] = cid
            call.setdefault("question_ids", plan_by_id[cid].get("question_ids", []))
            call.setdefault("tool", plan_by_id[cid].get("tool"))
            call.setdefault("call_kind", plan_by_id[cid].get("call_kind", "required"))
            call.setdefault("status", call.get("transport_status", "EXECUTION_ERROR"))
            call.setdefault("business_status", (call.get("structured") or {}).get("status"))
            if call.get("response_sha256"):
                raw = call.get("raw_response")
                structured = call.get("structured")
                if raw is not None and sha(canonical(raw)) != call["response_sha256"]:
                    raise ValueError("capture_response_hash_mismatch:" + cid)
                if structured is not None and call.get("structured_sha256") and sha(canonical(structured)) != call["structured_sha256"]:
                    raise ValueError("capture_structured_hash_mismatch:" + cid)
                if invocation.get("raw_response") is not None and invocation.get("response_sha256") and sha(canonical(invocation["raw_response"])) != invocation["response_sha256"]:
                    raise ValueError("capture_invocation_response_hash_mismatch:" + cid)
                if invocation.get("structured") is not None and invocation.get("structured_sha256") and sha(canonical(invocation["structured"])) != invocation["structured_sha256"]:
                    raise ValueError("capture_invocation_structured_hash_mismatch:" + cid)
            normalized.append(call)
        if seen != set(plan_by_id):
            raise ValueError("capture_missing_call_records")
        return {"archive_sha256": archive_sha, "manifest": manifest, "plan": plan,
                "questions": questions, "result": result, "calls": normalized}


def project(dataset: str, captured: dict) -> dict:
    """Project only directly observed execution states and conservative signals."""
    records, questions_out = [], []
    plan_calls = {x.get("call_id"): x for x in captured["plan"].get("calls", [])}
    def referenced_parent(value: Any) -> str | None:
        if isinstance(value, dict):
            if isinstance(value.get("$value"), dict) and isinstance(value["$value"].get("from_call_id"), str):
                return value["$value"]["from_call_id"]
            for child in value.values():
                found = referenced_parent(child)
                if found:
                    return found
        if isinstance(value, list):
            for child in value:
                found = referenced_parent(child)
                if found:
                    return found
        return None
    for call in captured["calls"]:
        structured = call.get("structured") if isinstance(call.get("structured"), dict) else {}
        status = call.get("status") or call.get("transport_status") or "EXECUTION_ERROR"
        business = call.get("business_status")
        if status == "NOT_RUN" and call.get("call_kind") == "conditional":
            parent_id = call.get("conditional_on") or call.get("parent_call_id") or referenced_parent(plan_calls.get(call["plan_call_id"], {}).get("arguments"))
            parent = next((x for x in captured["calls"] if x.get("plan_call_id") == parent_id), None)
            outcome = "CONDITIONAL_SKIP_UPSTREAM_ERROR" if parent and (parent.get("business_status") in {"error", "not_found"} or parent.get("status") not in {"RESPONSE_RECEIVED", "NOT_RUN"}) else "CONDITIONAL_SKIP"
        else:
            outcome = {"ok": "OK", "partial": "PARTIAL", "not_found": "NO_MATCH",
                       "not_supported": "UNSUPPORTED", "error": "BUSINESS_ERROR"}.get(business, status)
        obs = []
        def add(code: str, path: tuple[str | int, ...], component: str = "UNKNOWN", certainty: str = "UNKNOWN") -> None:
            evidence = value_witness(call, path)
            existing = next((x for x in obs if x["code"] == code), None)
            if existing is None:
                obs.append({"code": code, "primary_component": component,
                            "cause_certainty": certainty,
                            "observation_certainty": "CONFIRMED_OBSERVATION",
                            "evidence": [evidence]})
            elif evidence not in existing["evidence"]:
                existing["evidence"].append(evidence)
        if business == "partial" and isinstance(structured.get("status"), str):
            add("PARTIAL_REPORTED", ("structured", "status"))
        if business == "not_found" and isinstance(structured.get("status"), str):
            add("NO_MATCH_IN_SCOPE", ("structured", "status"))
        data = structured.get("data") if isinstance(structured.get("data"), dict) else {}
        coverage = structured.get("coverage") if isinstance(structured.get("coverage"), dict) else {}
        for group in (coverage, data):
            for key, value in group.items():
                lowered = str(key).casefold()
                if value is False and "whole_site_search" in lowered:
                    base = "coverage" if group is coverage else "data"
                    add("LIMITED_SEARCH", ("structured", base, key))
                elif value is False and any(term in lowered for term in ("complete", "exhaustive", "site_wide", "all_pages", "coverage", "discovery")):
                    base = "coverage" if group is coverage else "data"
                    add("LIMITED_COVERAGE", ("structured", base, key))
                if value is True and "site_wide_search" in lowered:
                    pass
        search_scope = data.get("search_scope")
        if search_scope is not None:
            add("LIMITED_SEARCH", ("structured", "data", "search_scope"))
        elif any(k in coverage for k in ("searched_pages", "searched_captured_services", "registered_pages", "registered_documents")):
            k = next(k for k in ("searched_pages", "searched_captured_services", "registered_pages", "registered_documents") if k in coverage)
            add("LIMITED_SEARCH", ("structured", "coverage", k))
        # A structured schema may explicitly report that a domain field is absent.
        for root, values in (("data", data), ("coverage", coverage)):
            for field in ("structured_loan_fields", "structured_deposit_fields"):
                if values.get(field) is False:
                    add("STRUCTURED_FIELDS_UNVERIFIED", ("structured", root, field))
        # Keep document presence, text extraction and glyph quality distinct.
        text_for_quality = json.dumps(data.get("content", ""), ensure_ascii=False)
        if re.search(r"/g\d+|uni\d{3,}", text_for_quality, re.IGNORECASE):
            key = "content"
            add("PDF_GLYPH_CORRUPTION", ("structured", "data", key))
            if data.get("extraction_quality") == "native_text_extracted":
                add("PDF_GLYPH_CORRUPTION", ("structured", "data", "extraction_quality"))
        if data.get("native_text_discarded") is True:
            add("PDF_TEXT_WITHHELD", ("structured", "data", "native_text_discarded"))
            for key in ("content", "encoded_glyph_token_count"):
                if key in data:
                    add("PDF_TEXT_WITHHELD", ("structured", "data", key))
        # Report explicit reference-only rates without converting them into numeric rates.
        for key in ("rate_terms", "rate_statements", "interest_rate_statements", "fee_terms"):
            value = data.get(key)
            if value not in (None, [], ""):
                text = json.dumps(value, ensure_ascii=False).casefold()
                numeric = any(ch.isdigit() for ch in text)
                if any(term in text for term in ("مصوبه", "تعرفه", "طبق", "مرجع", "بانک مرکزی")):
                    for path, leaf in leaves(value, ("structured", "data", key)):
                        if isinstance(leaf, str):
                            add("RATE_REFERENCE_ONLY", path)
                elif not numeric and any(term in text for term in ("نرخ", "بدون سود", "سود ندارد", "درصد")) and not any(term in text for term in ("کارمزد", "جریمه", "تعرفه", "مصوبه", "بانک مرکزی")):
                    add("RATE_NOT_NUMERIC", ("structured", "data", key))
            elif key in data and value is None and key == "interest_rate_statements":
                title = str(data.get("title", ""))
                if any(term in title for term in ("کوتاه مدت", "بلندمدت", "بلند مدت")):
                    add("RATE_NOT_NUMERIC", ("structured", "data", key))
        for root, values in (("data", data), ("coverage", coverage)):
            for key, value in values.items():
                text = str(value).casefold()
                if ("source" in key.casefold() and any(term in text for term in ("missing", "not_found", "unavailable", "absent"))) or (key.casefold() == "error" and "replay" in text):
                    add("REPLAY_SOURCE_MISSING", ("structured", root, key))
        refs = data.get("external_references")
        if isinstance(refs, list):
            for i, ref in enumerate(refs):
                if isinstance(ref, dict) and any(ref.get(k) is False or str(ref.get(k, "")).casefold() in {"unverified", "not_checked", "unknown"} for k in ("destination_verified", "verified", "reviewed", "verification_status")):
                    k = next(k for k in ("destination_verified", "verified", "reviewed", "verification_status") if k in ref)
                    add("DESTINATION_UNVERIFIED", ("structured", "data", "external_references", i, k))
                    break
        if isinstance(coverage.get("service_relationships_mapped"), (int, float, bool)) and coverage.get("service_relationships_mapped") in (False, 0):
            add("FAQ_RELATION_UNMAPPED", ("structured", "coverage", "service_relationships_mapped"))
        if coverage.get("platforms_confirmed") is False:
            add("DESTINATION_UNVERIFIED", ("structured", "coverage", "platforms_confirmed"))
        undated_key = next((k for k in ("undated_cards", "undated_items") if k in coverage and coverage[k]), None)
        if undated_key:
            add("UNDATED_NEWS", ("structured", "coverage", undated_key))
        if coverage.get("site_wide_search") is False:
            add("LIMITED_COVERAGE", ("structured", "coverage", "site_wide_search"))
        if isinstance(data.get("contact_assets"), list) and coverage.get("image_number_extracted") is False:
            add("IMAGE_TEXT_NOT_EXTRACTED", ("structured", "coverage", "image_number_extracted"))
        warnings = structured.get("warnings")
        if business == "not_supported" and isinstance(warnings, list):
            for i, warning in enumerate(warnings):
                text = str(warning).casefold()
                if "get" in text and "post" in text:
                    add("POLICY_GET_ONLY", ("structured", "status"), "POLICY", "CONFIRMED")
                    add("POLICY_GET_ONLY", ("structured", "warnings", i), "POLICY", "CONFIRMED")
                    break
        if business == "not_supported":
            methods = structured.get("allowed_methods") or data.get("allowed_methods")
            if methods and "GET" in str(methods).upper() and "POST" in str(methods).upper():
                path = ("structured", "allowed_methods") if "allowed_methods" in structured else ("structured", "data", "allowed_methods")
                add("POLICY_GET_ONLY", path, "POLICY", "CONFIRMED")
        if isinstance(data.get("items"), list) and not data["items"] and coverage.get("xml_feed_validated") is True:
            add("RSS_VALID_EMPTY", ("structured", "data", "items"))
            add("RSS_VALID_EMPTY", ("structured", "coverage", "xml_feed_validated"))
        if coverage.get("xml_feed_validated") is False and isinstance(data.get("feeds"), list) and data["feeds"]:
            add("RSS_LINK_ONLY", ("structured", "coverage", "xml_feed_validated"))
            add("RSS_LINK_ONLY", ("structured", "data", "feeds"))
        # A missing structured value beside a relevant textual value is an extraction gap, not missing bank content.
        for numeric_key, text_key in (("account_minimum_balance", "sections"), ("maximum_amount", "amount_statements")):
            if data.get(numeric_key) is None and data.get(text_key):
                candidates = []
                for path, leaf in leaves(data[text_key], ("structured", "data", text_key)):
                    if isinstance(leaf, str) and any(term in leaf.casefold() for term in ("ریال", "تومان", "میلیون", "میلیارد")):
                        if numeric_key == "account_minimum_balance" and "افتتاح" in leaf:
                            candidates.append(path)
                        elif numeric_key == "maximum_amount" and ("وام" in leaf or "تسهیلات" in leaf or "مبلغ" in leaf):
                            candidates.append(path)
                if candidates:
                    add("STRUCTURED_TEXT_GAP", ("structured", "data", numeric_key))
                    add("STRUCTURED_TEXT_GAP", candidates[0])
        # A qualified lottery balance is explicitly not an opening minimum.
        for path, leaf in leaves(data):
            if isinstance(leaf, str) and "قرعه" in leaf and "حداقل موجودی" in leaf and "شرکت در قرعه" in leaf and any(term in leaf for term in ("روز", "ماه")) and any(term in leaf for term in ("ریال", "تومان")):
                add("QUALIFIED_AMOUNT_NOT_OPENING", ("structured", "data", *path))
                break
        # Textually distinct amounts under the same product can be a real conflict.
        section_texts = [(path, value) for path, value in leaves(data.get("sections", []), ("structured", "data", "sections"))
                         if isinstance(value, str) and "حداقل" in value and any(term in value for term in ("افتتاح", "سپرده"))]
        amounts = []
        for path, value in section_texts:
            nums = tuple(re.findall(r"\d[\d.,]*", value))
            if nums:
                amounts.append((path, value, nums))
        if len(amounts) > 1 and len({x[2] for x in amounts}) > 1 and len({x[1].split("حداقل",1)[0].strip() for x in amounts}) == 1:
            add("CONFLICTING_VALUES", amounts[0][0])
            add("CONFLICTING_VALUES", amounts[1][0])
        # Preserve numeric field absence as a separately witnessed content limitation.
        product_context = " ".join(str(data.get(k, "")) for k in ("title", "service_type", "published_intro")).casefold()
        fx_product = any(term in product_context for term in ("ارز", "foreign exchange", "currency loan", "fx loan"))
        absent_terms = ("amount_statements", "rate_statements", "repayment_statements") if any(k in data for k in ("amount_statements", "rate_statements", "repayment_statements")) else ("maximum_amount", "rate", "repayment_period")
        if fx_product and all(k in data and data.get(k) in (None, [], "") for k in absent_terms):
            for k in absent_terms:
                add("FINANCIAL_TERMS_NOT_OBSERVED", ("structured", "data", k))
        # Distinguish a reported restricted news source from date validation and RSS linkage.
        if "coverage" in coverage and "homepage-linked" in str(coverage.get("coverage", "")):
            add("NEWS_COVERAGE_INCOMPLETE", ("structured", "coverage", "coverage"))
            news = data.get("news") or []
            if news and isinstance(news[0], dict) and news[0].get("published_at") is None:
                add("NEWS_COVERAGE_INCOMPLETE", ("structured", "data", "news", 0, "published_at"))
        err = structured.get("error")
        if isinstance(err, dict) and err.get("code") == "invalid_jalali_date":
            for path in (("arguments", "from_date"), ("arguments", "to_date"), ("structured", "error", "code"), ("structured", "error", "message")):
                try:
                    value_witness(call, path)
                except (KeyError, TypeError):
                    continue
                add("CALENDAR_ARGUMENT_MISMATCH", path, "G04", "CONFIRMED")
        if call.get("freshness") == "live" and structured.get("sources") == []:
            add("FRESHNESS_UNVERIFIED", ("structured", "freshness"))
            add("FRESHNESS_UNVERIFIED", ("structured", "sources"))
        if business == "error":
            err = structured.get("error")
            if isinstance(err, dict):
                text = " ".join(str(v) for v in err.values()).casefold()
                if str(err.get("code", "")).casefold() == "replay_source_missing":
                    add("REPLAY_SOURCE_MISSING", ("structured", "error", "code"), "TEST_DATA", "CONFIRMED")
                    add("REPLAY_SOURCE_MISSING", ("structured", "error", "message"), "TEST_DATA", "CONFIRMED")
                if any(term in text for term in ("source", "replay", "snapshot")):
                    key = next((k for k, v in err.items() if any(term in str(v).casefold() for term in ("source", "replay", "snapshot"))), None)
                    if key is not None:
                        add("REPLAY_SOURCE_MISSING", ("structured", "error", key))
        # Conditional skips and unsupported conditions remain execution facts only.
        if call.get("response_sha256") is None and status != "NOT_RUN":
            # Missing response identity is represented as a row state only; no unverifiable observation is invented.
            pass
        records.append({"dataset": dataset, "plan_call_id": call["plan_call_id"], "outcome": outcome,
                        "response_sha256": call.get("response_sha256"), "question_ids": list(call.get("question_ids", [])),
                        "observations": obs})
    for q in captured["questions"].get("questions", []):
        questions_out.append({"dataset": dataset, "question_id": q["id"], "answer": None,
                              "score": None, "semantic_acceptance": "GOLD_PENDING"})
    # Import locally to keep the reader usable for integrity-only tooling and
    # avoid coupling archive normalization to an answer/Gold implementation.
    from g04_r3_facts import extract_question_facts
    question_facts = extract_question_facts(dataset, captured)
    # Replay and live captures now pass through the same field-level evaluator.
    # The replay mode deliberately keeps all answers/scores unset; this is an
    # assessment of captured evidence, not a bank answer or semantic Gold.
    from g04_evaluator import evaluate_questions
    assessments = evaluate_questions(captured["plan"], captured["questions"], captured["calls"],
                                     mode="replay", capture_started_at_utc=captured.get("result", {}).get("started_at_utc"))
    for row in assessments:
        row["dataset"] = dataset
    from g04_diagnostics import diagnose, validate_diagnosis
    diagnosis = diagnose(captured["plan"], captured["questions"], captured["calls"], assessments,
                         run_id=str(captured.get("result", {}).get("run_id") or captured.get("archive_sha256", "replay")),
                         run_kind="OWNER_CAPTURE_REPLAY", archive_sha256=captured.get("archive_sha256"),
                         plan_sha256=None, questions_sha256=None)
    validate_diagnosis(diagnosis)
    return {"records": records, "question_facts": question_facts, "questions": questions_out,
            "assessments": assessments, "diagnosis": diagnosis}


def export_capture_handoff(path: Path, bank: str, output: Path) -> dict:
    """Write the shared technical-only replay artifact before semantic replay."""
    from g04_technical_export import build_capture_payload, write_json_atomic
    payload = build_capture_payload(path, bank)
    write_json_atomic(output, payload)
    return payload


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--tourism", type=Path, required=True)
    p.add_argument("--saman", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--handoff-dir", type=Path,
                   help="Directory for the per-bank technical-only JSON handoffs; defaults beside --out.")
    a = p.parse_args()
    # Emit the same technical-only contract used by the live runner before the
    # legacy fact/evaluator path. A later semantic or diagnostic failure must
    # not prevent the owner from receiving the untouched technical evidence.
    handoff_dir = a.handoff_dir or a.out.with_name(a.out.stem + "-llm-handoffs")
    handoff_dir.mkdir(parents=True, exist_ok=False)
    out = {"records": [], "question_facts": [], "questions": [], "assessments": [], "diagnoses": []}
    for ds, path in (("tourism", a.tourism), ("saman", a.saman)):
        captured = load_capture(path)
        export_capture_handoff(path, ds, handoff_dir / f"{ds}.json")
        projected = project(ds, captured)
        for key in ("records", "question_facts", "questions", "assessments"):
            out[key].extend(projected[key])
        out["diagnoses"].append(projected["diagnosis"])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(out["records"]), "questions": len(out["questions"]),
                      "assessments": len(out["assessments"]), "facts": len(out["question_facts"]),
                      "diagnoses": len(out["diagnoses"]), "semantic_acceptance": "GOLD_PENDING",
                      "technical_handoffs": {"directory": str(handoff_dir.resolve()),
                                              "banks": ["tourism", "saman"]}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
