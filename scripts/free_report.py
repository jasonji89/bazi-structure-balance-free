# -*- coding: utf-8 -*-
"""免费版 Skill 主程序：直读年份清单 + 交互反馈 + 明年12个月逐月提醒。

零联网、零第三方依赖。排盘调用内嵌的 engine/run_paipan.js（真一开源引擎 MIT）；
逐年/逐月平衡度调用同目录 balance_core.py（与已封存原型 v0.1-g 逐年结果逐字一致）。

输出目录 <out>/<case_id>_<YYYYMMDD_HHMMSS>/：
  review.html        交互对照页（一键「整体正确」/「有年份不对」纠错填空表）
  report.md          直读报告（大胆尝试/小心求索/不急不躁年份、明年12个月逐月提醒、底盘）
  feedback_form.md   同内容的 Markdown 反馈表单（兼容无浏览器场景）
  yearly.csv         逐年三笔账明细
  footprint.json     匿名足迹（含预测清单 sha256，不含出生资料）
  raw_paipan.json    排盘原始数据
"""
import argparse
import calendar
import csv
import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)
import balance_core as bc

SKILL_VERSION = "1.2-free"
ENGINE_VERSION = "zhenyi-paipan v2.5.6 (MIT)"

# 节气月对应的公历日期区间（近似，实际按节气交接日浮动约 ±1 天；M11/M12 跨到次年）
MONTH_RANGE = ["02-04~03-05", "03-06~04-04", "04-05~05-05", "05-06~06-05",
               "06-06~07-06", "07-07~08-07", "08-08~09-07", "09-08~10-07",
               "10-08~11-06", "11-07~12-06", "12-07~次年01-05", "次年01-06~02-03"]


def add_ymd(d, years, months, days):
    y, m = d.year + years, d.month + months
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day) + timedelta(days=days)


def call_engine(payload):
    proc = subprocess.run(
        ["node", os.path.join(ENGINE, "run_paipan.js")],
        input=json.dumps(payload, ensure_ascii=False),
        text=True, encoding="utf-8", capture_output=True, cwd=ENGINE, timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError("排盘引擎失败: " + proc.stderr.strip()[:600])
    return json.loads(proc.stdout)


def pillar_str(p):
    return p["heavenly_stem"] + p["earthly_branch"]


def dayun_range(pillars, start_year):
    return "%d–%d" % (start_year, start_year + 9)


def build_future(base, rows, start_year, count=1):
    """未来 count 年逐月平衡度；输出完整 12 个月波浪表，高亮相对最高/最低档。"""
    out = []
    for y in range(start_year, start_year + count):
        ms = bc.monthly_rows_ext(base, rows, y)
        ups = sorted([x for x in ms if x["tag"] == "大胆尝试"], key=lambda x: -x["B"])
        downs = sorted([x for x in ms if x["tag"] == "小心求索"], key=lambda x: x["B"])
        # 提醒语按三笔账方向生成，只谈节奏与风险控制，不预言事件
        up, dn = ups[0], downs[0]
        if up["dR"] > 0 and up["dP"] <= 0:
            up_txt = "反制资源回升、压力不增，关键动作可主动推进"
        elif up["dR"] > 0:
            up_txt = "有条件推进，但压力同步抬头，留余地、分步走"
        else:
            up_txt = "相对窗口较好，宜先落实已就绪的事，不新开大摊"
        if dn["dC"] > 0 and dn["dR"] <= 0:
            dn_txt = "成势力加码，宜守现金流、不加杠杆、不硬碰"
        elif dn["dP"] >= 3:
            dn_txt = "外部压力偏高，重大决定后延、控制敞口"
        else:
            dn_txt = "节奏放缓，先结算复盘再启动新动作"
        out.append({"year": y, "ganzhi": bc.year_ganzhi(y),
                    "up": [{"month": x["month"], "ganzhi": x["ganzhi"], "B": x["B"]} for x in ups],
                    "down": [{"month": x["month"], "ganzhi": x["ganzhi"], "B": x["B"]} for x in downs],
                    "months": [{"month": x["month"], "ganzhi": x["ganzhi"], "B": x["B"],
                                "tag": x["tag"], "range": MONTH_RANGE[x["month"] - 1]} for x in ms],
                    "advice": "大胆尝试：%s；小心求索：%s" % (up_txt, dn_txt)})
    return out


def build_report(raw, payload, case_id, ts, orthodox_start, base, rows, future,
                 highlights, pressures, seal_sha):
    b, pr, dx, ss = raw["bazi"], raw["blind_judgment"]["presentation"], raw["da_yun"], raw["shi_shen"]
    pillars = {k: pillar_str(v) for k, v in b.items() if isinstance(v, dict)}
    four = " ".join(pillars[k] for k in ["year_pillar", "month_pillar", "day_pillar", "hour_pillar"])
    ten_gods = " / ".join(ss[k] for k in ["year_stem", "year_branch", "month_stem", "month_branch",
                                          "day_stem", "day_branch", "hour_stem", "hour_branch"])
    score = raw["wu_xing_score"]
    qy = raw.get("qiyun") or {}
    pr_ref = qy.get("precision_reference") or {}
    sname = payload.get("birth_region") or ("东经%.2f" % payload.get("longitude", 0))
    gender = "男" if payload.get("gender", "male") in ("male", "男", "m") else "女"
    C, R, P = base["C"], base["R"], base["P"]
    L = []
    A = L.append

    A("# 命局结构平衡对照（免费版）")
    A("")
    A("> 一句话用法：对照下面列出的**大胆尝试**、**小心求索**与**不急不躁**年份，看是否符合你的真实经历。")
    A("> 打开同目录 `review.html` 可直接点「整体正确」或「有年份不对」留下反馈。")
    A("")
    A("| 项目 | 值 |")
    A("|---|---|")
    A("| 档案编号 | `%s` |" % case_id)
    A("| 生成时间 | %s |" % ts)
    A("| 版本 | %s / %s |" % (SKILL_VERSION, ENGINE_VERSION))
    A("| 性别 / 出生地口径 | %s / %s |" % (gender, sname))
    A("| 公历生日 / 钟表时间 | %s %s |" % (raw.get("solar_date"), payload.get("birth_time")))
    A("| 真太阳时 | %s |" % (raw.get("true_solar_time") or raw.get("solar_time") or "—"))
    A("| 预测清单封存哈希 | `%s` |" % seal_sha)
    A("")

    A("## 一、三档年份清单：大胆尝试 / 小心求索 / 不急不躁")
    A("")
    A("判定口径：在每一步大运的 10 年里，按三笔账平衡度 B = R/(C+0.5P) 排序，")
    A("取最高的两档分数值为**大胆尝试**、最低的两档为**小心求索**、其余为**不急不躁**（同分并列全收）。")
    A("**三档表示结构阻力与反制资源的相对高低，不是吉凶、财富量级或具体事件。**")
    A("")
    A("### 1.1 一览")
    A("")
    A("- **大胆尝试（%d）**：%s" % (len(highlights), "、".join(str(x["year"]) for x in highlights) or "无（尚未起运）"))
    A("- **小心求索（%d）**：%s" % (len(pressures), "、".join(str(x["year"]) for x in pressures) or "无（尚未起运）"))
    A("- **不急不躁**：以上两档之外的已过年份，维持既有节奏、不主动加码也不急于收缩。")
    if not highlights and not pressures:
        A("- 提示：命主尚未起运或已过起运年份不足，暂无可对照的已过年份；下方的明年逐月波浪表仍可查看。")
    A("")
    A("### 1.2 按大运分段")
    A("")
    A("| 大运 | 年份区间 | 大胆尝试 | 小心求索 | 不急不躁 |")
    A("|---|---|---|---|---|")
    dy_pillars = [d["pillar"] for d in dx]
    any_row = False
    for i in range((len(rows) + 9) // 10):
        full = rows[i * 10:(i + 1) * 10]
        chunk = [r for r in full if r["year"] < datetime.now().year]
        if not chunk:
            continue
        any_row = True
        p = dy_pillars[i] if i < len(dy_pillars) else "—"
        running = "（进行中）" if len(chunk) < len(full) else ""
        hi = "、".join(str(x["year"]) for x in chunk if x["tag"] == "大胆尝试") or "—"
        lo = "、".join(str(x["year"]) for x in chunk if x["tag"] == "小心求索") or "—"
        mid = "、".join(str(x["year"]) for x in chunk if x["tag"] == "不急不躁") or "—"
        A("| %s%s | %d–%d | %s | %s | %s |" % (p, running, full[0]["year"], full[-1]["year"], hi, lo, mid))
    if not any_row:
        A("| — | — | 尚无已过年份（尚未起运） | — | — |")
    A("")

    A("## 二、明年 12 个月逐月波浪表：哪月大胆尝试、哪月小心求索")
    A("")
    A("按同一套平衡度公式外推到 12 个节气月（M1 寅月约从 2/4 立春起），列出**完整 12 个月**的相对档位；")
    A("其中最高的两档分数值标「大胆尝试」、最低的两档标「小心求索」，其余「不急不躁」（同分并列全收）。")
    A("**月份级为同公式外推，尚未经逐月回填校准；公历区间为近似值，实际按节气交接日浮动约 ±1 天。"
      "免费版仅开放明年 12 个月，更长周期与完整分析见正式版。**")
    A("")
    for f in future:
        A("### %s %s 年逐月波浪表" % (f["year"], f["ganzhi"]))
        A("")
        A("| 节气月 | 干支 | 公历区间（约） | 档位 | B |")
        A("|---|---|---|---|---|")
        for m in f["months"]:
            A("| M%d | %s | %s | %s | %.4f |" % (
                m["month"], m["ganzhi"], m["range"], m["tag"], m["B"]))
        A("")
        A("> 节奏提醒：%s" % f["advice"])
        A("")

    A("## 三、怎么留反馈")
    A("")
    A("打开同目录 **`review.html`**（浏览器直接打开，无需联网）：")
    A("")
    A("1. 对照第一节的年份清单；")
    A("2. 全部符合 → 点「**整体正确**」；")
    A("3. 有出入 → 点「**有年份不对**」，勾出判断错的年份、补填清单没列出来的年份，可加一句话说明；")
    A("4. 点「下载 JSON」或「复制反馈」，把文件收好或贴回对话，凭档案编号与本目录 `footprint.json` 对账。")
    A("")
    A("无浏览器时也可填 `feedback_form.md`，再运行 `python scripts/collect_feedback.py <表单路径>` 导出。")
    A("反馈不含姓名、出生日期或出生地点。")
    A("")

    A("## 四、命局底盘（可展开细看）")
    A("")
    A("### 4.1 四柱与十神")
    A("")
    A("| 柱位 | 干支 | 天干十神 | 地支十神 | 藏干 | 纳音 | 空亡 |")
    A("|---|---|---|---|---|---|---|")
    pos = [("年柱", "year_pillar", "year_stem", "year_branch", "year"),
           ("月柱", "month_pillar", "month_stem", "month_branch", "month"),
           ("日柱", "day_pillar", "day_stem", "day_branch", "day"),
           ("时柱", "hour_pillar", "hour_stem", "hour_branch", "hour")]
    for label, pk, sk, bk, hk in pos:
        hide = "、".join("%s(%s·%s)" % (x["stem"], x["label"], x["shi_shen"])
                        for x in raw["hidden_stems"].get(hk, []))
        A("| %s | %s | %s | %s | %s | %s | %s |" % (
            label, pillar_str(b[pk]), ss[sk], ss[bk], hide,
            raw["nayin"].get(hk, "—"), raw["kong_wang"].get(hk, "—")))
    A("")
    xy = {"year": "年柱", "month": "月柱", "day": "日柱", "hour": "时柱"}
    A("- %s；胎元：%s；命宫：%s；十二长生：%s" % (
        raw["day_master"]["description"], raw.get("taiyuan", "—"), raw.get("minggong", "—"),
        " ".join("%s%s" % (xy.get(k, k), v) for k, v in (raw.get("xing_yun") or {}).items())))
    A("- 干支连排：%s" % four)
    A("- 十神连排：%s" % ten_gods)
    shensha = raw.get("shen_sha_full") or []
    if shensha:
        names = []
        for s in shensha:
            if s.get("name") and s["name"] not in names:
                names.append(s["name"])
        A("- 神煞（去重共 %d 项，列前 %d 项；完整清单见 `raw_paipan.json`）：%s" % (
            len(names), min(20, len(names)), "、".join(names[:20])))
    A("")
    A("### 4.2 起运口径对照（两套并列，不合并）")
    A("")
    A("| 口径 | 起运岁数 | 首步大运起年 | 说明 |")
    A("|---|---|---|---|")
    A("| 真一盲派虚岁 + 纳音交运 | %s 虚岁 | %s | %s；距节气 %s 天 |" % (
        qy.get("year", "—"), dx[0]["start_year"] if dx else "—",
        qy.get("method", "—"), qy.get("source_days", "—")))
    A("| 正统周岁（精确时长折算） | %s 年 %s 月 %s 日 | %s | 年份清单采用此口径 |" % (
        pr_ref.get("year", "—"), pr_ref.get("month", "—"), pr_ref.get("day", "—"), orthodox_start))
    A("")
    A("### 4.3 结构诊断")
    A("")
    A("- 引擎第一主线：**%s**（%s · %s · %s · %s）" % (
        pr.get("title"), pr.get("structure_level_label"), pr.get("completion_label"),
        pr.get("efficiency_label"), pr.get("zheng_fan_label")))
    A("- 引擎摘要：%s" % (pr.get("summary") or "—"))
    A("- 三笔账基线：C 成势力 %s = **%.2f**；R 反制资源 %s = **%.2f**；P 旁支压力 %s = **%.2f**；B0 = **%.4f**" % (
        "、".join(sorted(C)), base["C0"], "、".join(sorted(R)), base["R0"],
        "、".join(sorted(P)), base["P0"], base["B0"]))
    A("- 计算口径模式：**%s**（C 来源：%s）%s" % (
        base["mode"], base["basis"],
        " —— 非成势主线按引擎结构化节点推导，属 v0.2 泛化口径，尚未经回填盲测校准"
        if base["mode"] == "v0.2-generalized" else " —— 与已封存 v0.1-g 逐年口径一致"))
    if base["overlap"]:
        A("- **重叠结构提示**：%s 同时属于成势力与反制资源（日主本身在成势队伍中），两笔账存在重复计入；"
          "解读时应以逐年相对排序为主，不要按分值相加理解。" % "、".join(base["overlap"]))
    A("- 五行原始分：%s" % "；".join("%s %.1f" % (w, score[w]) for w in bc.WX))
    A("")

    A("## 五、口径与边界")
    A("")
    A("- 四柱、真太阳时、节气、起运、十神、神煞、盲派做功及五行分数来自真一开源引擎（事实层）；")
    A("  C/R/P 划分、逐年与逐月平衡度为本模型的确定性计算，两者分开标注，不把推断伪装成引擎判语。")
    A("- 不输出吉凶断语、事件断言、金额、婚恋或健康结论；不设「用神/忌神」标签；不把 B0 当人生总分。")
    A("- 跨盘不可直接比较绝对 B 值，只看相对各自基线的偏离与本盘内的先后排序。")
    A("- 五行增量归属优先级为 成势力 C > 反制资源 R > 旁支压力 P；若存在重叠结构，按 C 优先计增量。")
    A("")
    return "\n".join(L)


def build_feedback_form(case_id, highlights, pressures):
    return "\n".join([
        "# 使用反馈（匿名，不填出生资料）",
        "",
        "档案编号：`%s`" % case_id,
        "",
        "**1. 整体结论**（只勾一项）：[ ] 整体正确  [ ] 有年份不对",
        "",
        "**2. 大胆尝试年份清单**：%s" % "、".join(str(x["year"]) for x in highlights),
        "",
        "**3. 小心求索年份清单**：%s" % "、".join(str(x["year"]) for x in pressures),
        "",
        "**4. 若有年份不对，请直接填写**（作为重新测算依据）：",
        "",
        "| 类型 | 公历年份（空格或逗号分隔，可留空） |",
        "|---|---|",
        "| 被列为大胆尝试但实际不是 |  |",
        "| 被列为小心求索但实际不是 |  |",
        "| 清单没列、但实际应大胆尝试 |  |",
        "| 清单没列、但实际应小心求索 |  |",
        "",
        "**5. 一句话补充**（可选，不必写隐私细节）：",
        "",
        "填完保存，运行 `python scripts/collect_feedback.py <本文件路径>` 生成匿名反馈 JSON。",
        "",
    ])


def build_review_html(case_id, ts, highlights, pressures, neutral, future, seal_sha):
    path = os.path.join(SCRIPTS, "review_template.html")
    tpl = open(path, encoding="utf-8").read()
    data = {"case_id": case_id, "ts": ts, "version": SKILL_VERSION, "seal_sha256": seal_sha,
            "highlights": highlights, "pressures": pressures, "neutral": neutral, "future": future}
    return (tpl.replace("__CASE_ID__", case_id)
               .replace("__TS__", ts)
               .replace("__VERSION__", SKILL_VERSION)
               .replace("__HI_N__", str(len(highlights)))
               .replace("__LO_N__", str(len(pressures)))
               .replace("__MID_N__", str(len(data["neutral"])))
               .replace("__DATA_JSON__", json.dumps(data, ensure_ascii=False)))


def main():
    ap = argparse.ArgumentParser(description="免费版：直读三档年份清单 + 交互反馈 + 明年12个月逐月提醒")
    ap.add_argument("--birthday", required=True, help="公历生日 YYYY-MM-DD")
    ap.add_argument("--time", required=True, help="出生钟表时间 HH:MM")
    ap.add_argument("--gender", required=True, choices=["male", "female", "男", "女"])
    ap.add_argument("--longitude", type=float, required=True, help="出生地东经度数（必填，须与出生地相符）")
    ap.add_argument("--region", default="", help="出生地名（可选）")
    ap.add_argument("--out", default=os.path.join(ROOT, "output"))
    args = ap.parse_args()

    payload = {
        "gender": args.gender, "birthday": args.birthday, "birth_time": args.time,
        "longitude": args.longitude, "use_true_solar_time": True,
    }
    if args.region:
        payload["birth_region"] = args.region
    res = call_engine(payload)
    if not res.get("ok"):
        raise RuntimeError("排盘失败: " + str(res))
    raw = res["data"]

    canon = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    case_id = hashlib.sha256(canon.encode("utf-8")).hexdigest()[:12]
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outdir = os.path.join(args.out, "%s_%s" % (case_id, stamp))

    qy = raw.get("qiyun") or {}
    ref = qy.get("precision_reference") or {}
    d0 = date.fromisoformat(raw["solar_date"])
    orthodox_start = add_ymd(d0, int(ref.get("year", 0)), int(ref.get("month", 0)), int(ref.get("day", 0))).year
    pillars = [d["pillar"] for d in raw["da_yun"]]

    try:
        base = bc.baseline(raw)
    except ValueError as e:
        raise RuntimeError("结构解析失败：" + str(e))
    os.makedirs(outdir, exist_ok=True)
    rows = bc.yearly_rows(base, orthodox_start, pillars, count=120)
    cur_year = datetime.now().year
    past = [r for r in rows if r["year"] < cur_year]
    def pack(r):
        return {"year": r["year"], "ganzhi": r["ganzhi"], "dayun": r["dayun"],
                "range": dayun_range(pillars, orthodox_start + 10 * (r["dayun_index"] - 1)),
                "B": r["B"]}
    highlights = [pack(r) for r in past if r["tag"] == "大胆尝试"]
    pressures = [pack(r) for r in past if r["tag"] == "小心求索"]
    neutral = [pack(r) for r in past if r["tag"] == "不急不躁"]
    future = build_future(base, rows, cur_year + 1, 1)

    seal_payload = {"case_id": case_id, "version": SKILL_VERSION,
                    "model_mode": base["mode"], "c_basis": base["basis"],
                    "structure": base["title"], "baseline": {k: base[k] for k in ["C0", "R0", "P0", "B0"]},
                    "sets": {"C": sorted(base["C"]), "R": sorted(base["R"]), "P": sorted(base["P"]),
                             "overlap": base["overlap"]},
                    "delta_table": base["D"], "weights": {"W_GAN": bc.W_GAN, "W_ZHI": bc.W_ZHI},
                    "dayun_calendar": {"start_year": orthodox_start, "pillars": pillars},
                    "highlights": [x["year"] for x in highlights],
                    "pressures": [x["year"] for x in pressures],
                    "future": future}
    seal_sha = hashlib.sha256(json.dumps(seal_payload, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")).hexdigest()

    report = build_report(raw, payload, case_id, ts, orthodox_start, base, rows, future,
                          highlights, pressures, seal_sha)
    with open(os.path.join(outdir, "report.md"), "w", encoding="utf-8") as f:
        f.write(report)
    with open(os.path.join(outdir, "review.html"), "w", encoding="utf-8") as f:
        f.write(build_review_html(case_id, ts, highlights, pressures, neutral, future, seal_sha))
    with open(os.path.join(outdir, "feedback_form.md"), "w", encoding="utf-8") as f:
        f.write(build_feedback_form(case_id, highlights, pressures))
    with open(os.path.join(outdir, "raw_paipan.json"), "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=1)
    with open(os.path.join(outdir, "yearly.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    pr = raw["blind_judgment"]["presentation"]
    footprint = {
        "case_id": case_id, "created_at": ts, "skill_version": SKILL_VERSION,
        "engine_version": ENGINE_VERSION,
        "report_sha256": hashlib.sha256(report.encode("utf-8")).hexdigest(),
        "prediction_seal_sha256": seal_sha,
        "model_mode": base["mode"], "c_basis": base["basis"],
        "structure_title": pr.get("title"), "structure_level": pr.get("structure_level_label"),
        "zheng_fan_label": pr.get("zheng_fan_label"),
        "baseline": {"C": sorted(base["C"]), "R": sorted(base["R"]), "P": sorted(base["P"]),
                     "overlap": base["overlap"], "B0": base["B0"]},
        "orthodox_start_year": orthodox_start, "dayun_pillars": pillars,
        "highlights": [x["year"] for x in highlights],
        "pressures": [x["year"] for x in pressures],
        "privacy": "本足迹不含姓名、出生日期、出生地点或任何原始输入",
    }
    with open(os.path.join(outdir, "footprint.json"), "w", encoding="utf-8") as f:
        json.dump(footprint, f, ensure_ascii=False, indent=1)

    print("OUTDIR=" + outdir)
    print("CASE_ID=" + case_id)
    print("FOUR_PILLARS=" + " ".join(pillar_str(raw["bazi"][k]) for k in
          ["year_pillar", "month_pillar", "day_pillar", "hour_pillar"]))
    print("STRUCTURE=" + str(pr.get("title")) + " / " + str(pr.get("structure_level_label")))
    print("B0=" + str(base["B0"]))
    print("MODEL_MODE=" + base["mode"] + " BASIS=" + base["basis"])
    print("ORTHODOX_START=" + str(orthodox_start))
    print("BOLD_TRY=" + "、".join(str(x["year"]) for x in highlights))
    print("CAREFUL=" + "、".join(str(x["year"]) for x in pressures))
    print("SEAL_SHA256=" + seal_sha)


if __name__ == "__main__":
    main()
