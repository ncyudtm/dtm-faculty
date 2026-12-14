#!/usr/bin/env python3
"""
科管系師資網站產生器
  - 讀 teachers.yml
  - 到學校研究成果資料庫（eRes）抓每位老師的成果（失敗時改用上次存的資料）
  - 輸出 site/ 資料夾：<老師號碼>/index.html（每位老師一頁研究成果，網址 = 統一網址/老師號碼）、index.html（網址清單）、404.html
用法：
  python build.py                    # 正式執行（會上網抓）
  python build.py --mock-dir _mock   # 用本機測試檔，不上網
  python build.py --offline          # 只用上次存的資料，不上網
"""
import argparse, datetime as dt, html, json, os, re, shutil, sys, time
from pathlib import Path

import requests, yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
CACHE = ROOT / "data" / "eres"
ERES = "https://web085004.adm.ncyu.edu.tw/eRes.pub/Res.aspx?thrid={}"
UA = {"User-Agent": "Mozilla/5.0 (dtm-site builder)"}
TZ = dt.timezone(dt.timedelta(hours=8))
SHOW = 8  # 每個分類先顯示幾筆，其餘收進「顯示其餘」


def esc(s):
    return html.escape(s or "", quote=True)


def join(parts, sep):
    return sep.join(p for p in parts if p)


# ------------------------------------------------------------------ eRes 解析
def strip_students(t):
    return re.sub(r"\s*[（(－—-]\s*指導學生[：:][^）)]*[）)]?\s*$", "", t)


def vol_pages(d):
    vol = d.get("卷數", "").strip()
    vol = "" if vol == "0" else vol
    pg = d.get("頁數", "").strip()
    return join([f"Vol. {vol}" if vol else "", f"pp. {pg}" if pg else ""], ", ")


# 每個分類顯示哪些欄位（不顯示經費、不顯示指導學生姓名）
SCHEMA = {
    "期刊論文": lambda d: dict(title=d.get("題目", ""), badge="通訊作者" if d.get("通訊作者") == "是" else "",
                               lines=[d.get("作者", ""), join([d.get("期刊名稱", ""), vol_pages(d)], "，")]),
    "會議論文": lambda d: dict(title=d.get("題目", ""), badge="通訊作者" if d.get("通訊作者") == "是" else "",
                               lines=[d.get("作者", ""), join([d.get("會議論文集或研討會名稱", ""), d.get("地點", "")], "，")]),
    "研究計畫": lambda d: dict(title=strip_students(d.get("計畫名稱", "")), badge="",
                               lines=[join([d.get("參與性質", ""), d.get("委辦單位", "")], "，"),
                                      join([d.get("開始日期", ""), d.get("結束日期", "")], " – ")]),
    "學術活動": lambda d: dict(title=d.get("活動地點/期刊學報/比賽名稱", "") or d.get("活動名稱", ""), badge="",
                               lines=[join([d.get("活動分類", ""), d.get("活動名稱", "")], "，")]),
    "推廣工作": lambda d: dict(title=d.get("推廣名稱", ""), badge="",
                               lines=[join([d.get("推廣類別", ""), d.get("推廣地點", "")], "，")]),
}


def own_rows(table):
    return [tr for tr in table.find_all("tr") if tr.find_parent("table") is table]


def cell_texts(tr):
    return [re.sub(r"\s+", " ", c.get_text(" ", strip=True)) for c in tr.find_all(["td", "th"], recursive=False)]


def parse(page_html):
    soup = BeautifulSoup(page_html, "html.parser")
    sections = []
    for table in soup.find_all("table"):
        rows = own_rows(table)
        if len(rows) < 3:
            continue
        first = re.sub(r"\s+", " ", rows[0].get_text(" ", strip=True))
        m = re.match(r"^(.+?)[（(]\s*共計\s*(\d+)\s*筆", first)
        if not m or m.group(1).strip() not in SCHEMA:
            continue
        name, total = m.group(1).strip(), m.group(2)
        header = cell_texts(rows[1])
        items = []
        for tr in rows[2:]:
            cs = cell_texts(tr)
            d = {h: (cs[i] if i < len(cs) else "") for i, h in enumerate(header)}
            it = SCHEMA[name](d)
            if it["title"]:
                it["year"] = d.get("年度", "")
                items.append(it)
        if items:
            sections.append({"name": name, "total": total, "items": items})
    return sections


def fetch(code, mock_dir):
    if mock_dir:
        p = Path(mock_dir) / f"{code}.html"
        return p.read_text(encoding="utf-8") if p.exists() else None
    last = None
    for i in range(3):
        try:
            r = requests.get(ERES.format(code), timeout=30, headers=UA)
            r.raise_for_status()
            if not r.encoding or r.encoding.lower() == "iso-8859-1":
                r.encoding = r.apparent_encoding
            return r.text
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    print(f"::warning::eRes {code} 抓取失敗：{last}")
    return None


def get_pubs(t, args):
    """回傳 (sections, 資料日期, 來源)；來源 = fresh / cache / none"""
    code = t.get("eres")
    if not code:
        return [], "", "none"
    cache_file = CACHE / f"{code}.json"
    today = dt.datetime.now(TZ).strftime("%Y/%m/%d")
    if not args.offline:
        text = fetch(code, args.mock_dir)
        if not args.mock_dir:
            time.sleep(1)  # 對學校系統客氣一點，每位老師之間間隔 1 秒
        sections = parse(text) if text else []
        if sections:
            CACHE.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps({"fetched_at": today, "sections": sections},
                                             ensure_ascii=False, indent=1), encoding="utf-8")
            return sections, today, "fresh"
        if text:
            print(f"::warning::eRes {code} 抓到頁面但找不到成果表格，可能改版了")
    if cache_file.exists():
        c = json.loads(cache_file.read_text(encoding="utf-8"))
        return c["sections"], c.get("fetched_at", ""), "cache"
    return [], "", "none"


# ------------------------------------------------------------------ HTML 產生
def page(title, desc, body, cls="", prefix=""):
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="stylesheet" href="{prefix}assets/style.css">
</head>
<body class="{cls}">
<div class="wrap">
{body}
</div>
</body>
</html>
"""


def item_html(it):
    badge = f'<span class="tag">{esc(it["badge"])}</span>' if it.get("badge") else ""
    meta = "".join(f'<div class="meta">{esc(s)}</div>' for s in it.get("lines", []) if s)
    return f'<div class="item"><div class="title">{esc(it["title"])}{badge}</div>{meta}</div>'


def group_by_year(items):
    groups = []
    for it in items:
        y = it.get("year") or "—"
        if groups and groups[-1][0] == y:
            groups[-1][1].append(it)
        else:
            groups.append((y, [it]))
    return groups


def groups_html(groups):
    return "".join(
        f'<div class="yr"><div class="ylabel"><b>{esc(y)}</b>{f"<span>{len(its)} 筆</span>" if len(its) > 1 else ""}</div>'
        f'<div class="yitems">{"".join(item_html(i) for i in its)}</div></div>' for y, its in groups)


def panel_html(items):
    groups = group_by_year(items)
    shown, count, k = [], 0, 0
    while k < len(groups) and count < SHOW:  # 先顯示到累計 SHOW 筆為止（整年一起顯示）
        shown.append(groups[k])
        count += len(groups[k][1])
        k += 1
    rest = groups[k:]
    body = groups_html(shown)
    if rest:
        n = sum(len(g[1]) for g in rest)
        body += f'<details class="more"><summary>顯示其餘 {n} 筆</summary>{groups_html(rest)}</details>'
    return body


def stats_html(sections):
    tiles = "".join(f'<div class="stat"><b>{esc(s["total"])}</b><span>{esc(s["name"])}</span></div>' for s in sections[:6])
    return f'<div class="stats">{tiles}</div>' if tiles else ""


def teacher_page(t, cfg, sections, fetched_at, source):
    link = ERES.format(t["eres"])
    back = (f'<a href="{esc(t["page_url"])}">← 回{esc(t["name"])}老師個人頁</a>' if t.get("page_url")
            else f'<a href="{esc(cfg["dept_url"])}">← 回系網首頁</a>')
    if sections:
        radios, labels, panels = [], [], []
        for i, s in enumerate(sections[:6]):
            radios.append(f'<input type="radio" name="pub" id="tab-{i}"{" checked" if i == 0 else ""}>')
            labels.append(f'<label for="tab-{i}">{esc(s["name"])}<b>{esc(s["total"])}</b></label>')
            panels.append(f'<section class="panel p{i}">{panel_html(s["items"])}</section>')
        main = (f'<div class="tabs">{"".join(radios)}<div class="tablist">{"".join(labels)}</div>'
                f'<div class="panels">{"".join(panels)}</div></div>')
        updated = f"資料更新：{esc(fetched_at)}" + "（本次更新失敗，顯示上次資料）" * (source == "cache")
    else:
        main = '<div class="empty">目前沒有可顯示的研究成果，請至研究成果資料庫查看。</div>'
        updated = ""
    body = f"""<header class="hero">
<div class="topbar">{back}<span>{esc(cfg['title'])}</span></div>
<div class="eyebrow">ACADEMIC OUTPUT　學術研究成果</div>
<h1>{esc(t['name'])}</h1><span class="pill">{esc(t.get('title', ''))}</span>
{stats_html(sections)}
</header>
<main class="card">{main}</main>
<div class="cta"><span>完整名單與最新資料，請至<a href="{esc(link)}" target="_blank" rel="noopener">研究成果資料庫</a>查看</span><span>{updated}</span></div>"""
    return page(f"{t['name']} 學術研究成果｜{cfg['title']}", f"{t['name']}（{t.get('title', '')}）學術研究成果", body, prefix="../")


def base_url(cfg=None):
    pub = (cfg or {}).get("public_url", "")
    if pub:
        return pub if pub.endswith("/") else pub + "/"
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" not in repo:
        return ""
    owner, name = repo.split("/", 1)
    host = f"https://{owner.lower()}.github.io/"
    return host if name.lower() == f"{owner.lower()}.github.io" else f"{host}{name}/"


def index_html(teachers, cfg):
    base = base_url(cfg)
    rows = "".join(
        f'<tr><td><b>{esc(t["name"])}</b><br><span class="meta">{esc(t.get("title", ""))}</span></td>'
        f'<td><a href="{esc(t["eres"])}/">開啟成果頁</a><code>{esc(base + t["eres"])}</code></td></tr>'
        for t in teachers if t.get("eres"))
    body = f"""<header class="lead"><h1>學術研究成果頁</h1>
<p>{esc(cfg['title'])}。網址格式：<b>統一網址／老師代號</b>。把右欄網址貼到 CMS 個人頁「學術研究成果」按鈕的連結。</p></header>
<table class="tbl"><thead><tr><th>老師</th><th>成果頁網址</th></tr></thead><tbody>{rows}</tbody></table>
<footer class="foot">資料每週自動從本校研究成果資料庫更新</footer>"""
    return page(f"學術研究成果頁｜{cfg['title']}", "學術研究成果頁網址清單", body, "plain")


def alias_page(code):
    return (f'<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">'
            f'<meta http-equiv="refresh" content="0; url=../{esc(code)}/"><link rel="canonical" href="../{esc(code)}/">'
            f'<title>前往 {esc(code)}</title></head><body><a href="../{esc(code)}/">前往 {esc(code)} 的學術研究成果</a></body></html>')


def not_found_page(cfg):
    return ("""<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>找不到頁面</title></head>
<body style="margin:0;font-family:'Noto Sans TC','Microsoft JhengHei',Arial,sans-serif;color:#0e1c26;display:grid;min-height:100vh;place-items:center;text-align:center;padding:24px">
<div><div style="font-size:48px;font-weight:800;color:#0F5C8E">404</div>
<p style="font-size:18px;margin:8px 0 20px">找不到這位老師的成果頁，請確認老師代號是否正確。</p>
<a href="./" style="display:inline-block;padding:11px 24px;background:#0F5C8E;color:#fff;border-radius:999px;font-weight:700;text-decoration:none">回網址清單</a>
<p style="margin-top:24px;color:#5a6b78;font-size:14px">""" + esc(cfg["title"]) + """</p></div></body></html>""")


# ------------------------------------------------------------------ 主程式
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock-dir", help="用本機 <代碼>.html 測試檔取代上網")
    ap.add_argument("--offline", action="store_true", help="只用上次存的資料")
    args = ap.parse_args()

    cfgall = yaml.safe_load((ROOT / "teachers.yml").read_text(encoding="utf-8"))
    cfg, teachers = cfgall["site"], cfgall["teachers"]

    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    shutil.copytree(ROOT / "assets", SITE / "assets")

    teachers = [t for t in teachers if t.get("eres")]
    stats = {"fresh": 0, "cache": 0, "none": 0}
    for t in teachers:
        sections, fetched_at, source = get_pubs(t, args)
        stats[source] += 1
        code = t["eres"]
        (SITE / code).mkdir()
        (SITE / code / "index.html").write_text(teacher_page(t, cfg, sections, fetched_at, source), encoding="utf-8")
        if code.lower() != code and not (SITE / code.lower()).exists():  # 小寫網址（/a0913）自動轉到正確網址；大小寫不分的系統（Windows/Mac）自動略過
            (SITE / code.lower()).mkdir()
            (SITE / code.lower() / "index.html").write_text(alias_page(code), encoding="utf-8")
        print(f"{t['name']}：{source}" + (f"（{'、'.join(s['name'] + s['total'] for s in sections)}）" if sections else ""))
    (SITE / "index.html").write_text(index_html(teachers, cfg), encoding="utf-8")
    (SITE / "404.html").write_text(not_found_page(cfg), encoding="utf-8")

    print(f"\n完成：最新 {stats['fresh']}、沿用舊資料 {stats['cache']}、無資料 {stats['none']}")
    if teachers and stats["fresh"] == 0 and stats["cache"] == 0 and not args.offline:
        sys.exit("所有老師都抓不到研究成果，可能 eRes 無法連線或已改版；本次不發布。")


if __name__ == "__main__":
    main()
