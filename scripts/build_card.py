"""Build the one-page persona-card PDF from data/manifest.json.

Pipeline (fully offline, no third-party SDK, no network):
  manifest.json -> single-file HTML (A4 print CSS) -> Edge headless
  --print-to-pdf -> deliverables/persona_card.pdf -> page-count assertion.

Run:  python scripts/build_card.py
Requires: a local Edge/Chrome binary; pypdf for the page-count assertion.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.json"
OUT_PDF = ROOT / "deliverables" / "persona_card.pdf"

EDGE_CANDIDATES = [
    r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    r"C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    r"C:/Program Files/Google/Chrome/Application/chrome.exe",
    r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
]


def find_browser() -> str:
    for path in EDGE_CANDIDATES:
        if Path(path).exists():
            return path
    raise SystemExit("no Edge/Chrome binary found")


def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def build_html(data: dict) -> str:
    p = data["persona"]
    chain_rows = "".join(
        f"<tr><td>{esc(n['node_key'])}</td><td>{esc(n['role'])}</td>"
        f"<td>{esc(n['veto_power'])}</td><td class='num'>{n['typical_cycle_days']}</td></tr>"
        for n in p["decision_chain"])
    metric_rows = "".join(
        f"<tr><td>{esc(m['name'])}<br><span class='key'>{esc(m['metric_key'])}</span></td>"
        f"<td>{esc(m['formula'])}</td><td>{esc(m['measurement_criteria'])}</td>"
        f"<td>{esc(m['data_source'])}</td></tr>"
        for m in p["value_measurement"])
    goals = "、".join(p["join_goals"])
    company_types = "、".join(p["company_type"]["categories"])
    concerns = "".join(
        f"<li><b>{esc(k)}</b>：{esc(v)}</li>"
        for k, v in p["concerns_detail"].items())
    flagged = "；".join(p["research_flagged_items"])
    budget = p["budget_habits"]
    events = p["event_expectations"]
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<style>
@page {{ size: A4; margin: 9mm 10mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
       font-size: 8.6pt; line-height: 1.42; color: #1a1a1a; margin: 0; }}
h1 {{ font-size: 14pt; margin: 0 0 2px; }}
h2 {{ font-size: 9.5pt; margin: 7px 0 3px; padding: 2px 6px;
     background: #eef2f7; border-left: 3px solid #345c8c; }}
.sub {{ color: #555; font-size: 8pt; margin-bottom: 4px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 8.1pt; }}
th, td {{ border: 0.6px solid #b9c4d2; padding: 2.5px 4px; text-align: left;
          vertical-align: top; }}
th {{ background: #f2f5f9; }}
.num {{ text-align: center; }}
.key {{ color: #666; font-size: 7.2pt; }}
ul {{ margin: 2px 0; padding-left: 16px; }}
li {{ margin: 1px 0; }}
.quote {{ font-style: italic; color: #333; background: #f7f8fa;
          padding: 4px 6px; border: 0.6px solid #d7dde5; }}
.badge {{ float: right; font-size: 8pt; color: #345c8c; border: 1px solid #345c8c;
          border-radius: 3px; padding: 1px 6px; }}
.note {{ color: #555; font-size: 7.4pt; margin-top: 5px; }}
</style></head><body>
<div class="badge">persona_id: {esc(p['persona_id'])} · 虚构示意</div>
<h1>会员画像卡：{esc(p['role_label'])}</h1>
<div class="sub">{esc(p['role_label_en'])} — 本卡全部内容为虚构示意，不含真实人物、真实企业或客户名称；标「待验证」条目见假设清单 H1–H7。</div>

<h2>企业类型</h2>
<div>{esc(company_types)}（仅类别标签）；规模区间：{esc(p['company_type']['size_range'])}</div>

<h2>加入目的</h2>
<div>按订单给定三项：{esc(goals)}。三项的优先级排序为待验证项（H6：品牌曝光次于商机获取）。</div>

<h2>内部决策链（decision_chain，4 个固定节点）</h2>
<table><tr><th>节点</th><th>角色与职责</th><th>否决权</th><th>周期(天)</th></tr>
{chain_rows}</table>
<div class="note">各节点 typical_cycle_days 为虚构示意值，列入待验证清单。</div>

<h2>预算审批习惯</h2>
<ul><li>{esc(budget['cycle'])}</li><li>{esc(budget['approval_rule'])}</li>
<li>{esc(budget['sensitivity'])}</li></ul>

<h2>对活动与撮合的期望</h2>
<ul><li>{esc(events['events'])}</li><li>{esc(events['matchmaking'])}</li>
<li>{esc(events['before_after'])}</li></ul>

<h2>价值衡量方式（value_measurement，3 项指标）</h2>
<table><tr><th>指标</th><th>公式</th><th>口径（measurement_criteria）</th><th>数据来源</th></tr>
{metric_rows}</table>

<h2>顾虑</h2>
<ul>{concerns}</ul>
<div class="note">两项的排序本身为待验证项（H4：信息安全先于时间成本）。</div>

<h2>虚构引语</h2>
<div class="quote">{esc(p['fictional_quote'])}</div>
<div class="note">待验证条目汇总：{esc(flagged)}。</div>
</body></html>"""


def main() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    html = build_html(data)

    browser = find_browser()
    with tempfile.TemporaryDirectory(prefix="p2794-card-") as tmp:
        profile = Path(tmp) / "profile"
        html_path = Path(tmp) / "card.html"
        html_path.write_text(html, encoding="utf-8")
        OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
        cmd = [browser, "--headless", "--disable-gpu", "--no-first-run",
               f"--user-data-dir={profile}",
               f"--print-to-pdf={OUT_PDF}",
               "--print-to-pdf-no-header",
               "--no-pdf-header-footer",
               html_path.as_uri()]
        result = subprocess.run(cmd, capture_output=True, timeout=120)
        if result.returncode != 0 or not OUT_PDF.exists():
            raise SystemExit(f"print-to-pdf failed: {result.stderr[:400]}")

    from pypdf import PdfReader

    pages = len(PdfReader(str(OUT_PDF)).pages)
    print(f"PDF built: {OUT_PDF.name}, pages={pages}")
    if pages != 1:
        raise SystemExit(f"FAIL: persona card must be exactly 1 page, got {pages}")
    print("PAGE_COUNT_PASS")


if __name__ == "__main__":
    main()
