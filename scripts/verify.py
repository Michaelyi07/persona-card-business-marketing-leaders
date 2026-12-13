"""Per-gate fail-closed verification for the persona card delivery.

Gates (each must pass, else exit 1 — fail-closed):
  G1 decision chain: exactly 4 nodes, each with role / veto_power /
     typical_cycle_days
  G2 value measurement: exactly 3 metrics, each with non-empty formula /
     measurement_criteria / data_source, keys as promised
  G3 hypotheses: >= 5 items (we ship 7), each with statement /
     validation_method / pass_threshold; CSV row count matches
  G4 fictional-data scan: no ticket codes, no local machine paths, no
     secret-shaped strings in any deliverable text; fictional markers
     present; order-verbatim items present (three join goals, two concerns)
  G5 PDF: exists and is exactly 1 page

Run: python scripts/verify.py   (log: evidence/verify_output.txt)
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.json"
CSV_PATH = ROOT / "deliverables" / "hypotheses.csv"
PDF_PATH = ROOT / "deliverables" / "persona_card.pdf"
LOG_PATH = ROOT / "evidence" / "verify_output.txt"

RESULTS: list[tuple[str, bool, str]] = []


def gate(gate_id: str, ok: bool, detail: str) -> None:
    RESULTS.append((gate_id, ok, detail))


def main() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    p = data["persona"]

    # G1 decision chain
    chain = p["decision_chain"]
    ok = len(chain) == 4 and all(
        n.get("role") and n.get("veto_power")
        and isinstance(n.get("typical_cycle_days"), int)
        for n in chain)
    keys = [n["node_key"] for n in chain]
    gate("G1 decision_chain",
         ok and keys == ["initiator", "budget_approver", "security_review",
                         "procurement"],
         f"nodes={len(chain)} keys={keys}")

    # G2 value measurement
    metrics = p["value_measurement"]
    ok = len(metrics) == 3 and all(
        m.get("formula") and m.get("measurement_criteria") and m.get("data_source")
        for m in metrics)
    mkeys = [m["metric_key"] for m in metrics]
    gate("G2 value_measurement",
         ok and mkeys == ["partner_sourced_pipeline_ratio",
                          "cost_per_qualified_lead", "event_roi"],
         f"metrics={len(metrics)} keys={mkeys}")

    # G3 hypotheses
    hyps = data["hypotheses"]
    ok = len(hyps) >= 5 and all(
        h.get("statement") and h.get("validation_method")
        and h.get("pass_threshold") for h in hyps)
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    csv_ok = (len(csv_rows) == len(hyps)
              and [r["hypothesis_id"] for r in csv_rows]
              == [h["hypothesis_id"] for h in hyps]
              and [r["statement"] for r in csv_rows]
              == [h["statement"] for h in hyps]
              and all(r["validation_method"] and r["pass_threshold"]
                      for r in csv_rows))
    gate("G3 hypotheses", ok and csv_ok,
         f"count={len(hyps)} (>=5), csv_rows={len(csv_rows)}, ids="
         f"{[h['hypothesis_id'] for h in hyps]}")

    # G4 fictional-data scan over all deliverable text
    corpus_files = [MANIFEST, CSV_PATH,
                    ROOT / "deliverables" / "persona_card.md",
                    ROOT / "deliverables" / "hypotheses.md",
                    ROOT / "README.md"]
    corpus = "\n".join(f.read_text(encoding="utf-8") for f in corpus_files
                       if f.exists())
    # Include the PDF's extracted text in the scan (if pypdf is available).
    if PDF_PATH.exists():
        try:
            from pypdf import PdfReader

            corpus += "\n" + "\n".join(
                page.extract_text() or ""
                for page in PdfReader(str(PDF_PATH)).pages)
        except Exception:
            pass
    # Ticket-code pattern assembled piecewise so this scanner never matches
    # its own pattern source (self-scan protection).
    ticket_re = re.compile("【S\\d-[A-Z]+-\\d+】|#" + r"\d{4,}\b")
    path_re = re.compile(r"[CD]:[\\/](Users|WorkBuddyProjects|tmp)")
    secret_re = re.compile(
        "(cph" + "_|sk-|ghp_|gho_|ak_|AKIA)[A-Za-z0-9]{8,}")
    hits = []
    for name, rx in (("ticket_code", ticket_re), ("local_path", path_re),
                     ("secret_shape", secret_re)):
        found = rx.findall(corpus)
        if found:
            hits.append(f"{name}:{found[:3]}")
    fictional_marked = ("虚构" in corpus)
    goals_verbatim = p["join_goals"] == ["拓展合作伙伴", "寻找创新供应商",
                                         "品牌曝光"]
    concerns_verbatim = p["concerns"] == ["信息安全", "时间成本"]
    gate("G4 fictional_scan",
         not hits and fictional_marked and goals_verbatim
         and concerns_verbatim,
         f"hits={hits or 'zero'}; fictional_marked={fictional_marked}; "
         f"join_goals_verbatim={goals_verbatim}; "
         f"concerns_verbatim={concerns_verbatim}")

    # G5 PDF single page
    ok = False
    detail = "persona_card.pdf missing"
    if PDF_PATH.exists():
        from pypdf import PdfReader

        pages = len(PdfReader(str(PDF_PATH)).pages)
        ok = pages == 1
        detail = f"pages={pages}"
    gate("G5 pdf_single_page", ok, detail)

    lines = [f"verify run {__import__('datetime').datetime.now().isoformat(timespec='seconds')} "
             f"python {sys.version.split()[0]}"]
    lines += [f"[{'PASS' if ok else 'FAIL'}] {gid}: {detail}"
              for gid, ok, detail in RESULTS]
    all_ok = all(ok for _, ok, _ in RESULTS)
    lines.append("VERIFY: " + ("PASS" if all_ok else "FAIL"))
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
