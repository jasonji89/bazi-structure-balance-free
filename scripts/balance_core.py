# -*- coding: utf-8 -*-
"""三笔账平衡度内核（v0.1-g 逐年口径 + 流月扩展）。

逐年公式与权重严格沿用已回归验证的 v0.1-g：
    B = R / (C + 0.5P)
    C = 成势力，R = 日主反制资源，P = 旁支压力
    C/R/P 按真一第一主线标题自动划分，五行增量由通用生克推导
    干权重 1.0、支权重 1.2

流月使用同一张增量表与同一组权重，只作为同公式外推；月份级尚未经回填校准。
"""
import re

WX = ["木", "火", "土", "金", "水"]
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
GAN = list("甲乙丙丁戊己庚辛壬癸")
ZHI = list("子丑寅卯辰巳午未申酉戌亥")
GAN_WX = dict(zip(GAN, ["木", "木", "火", "火", "土", "土", "金", "金", "水", "水"]))
ZHI_WX = dict(zip(ZHI, ["水", "土", "木", "木", "土", "火", "土", "火", "金", "金", "土", "水"]))
W_GAN, W_ZHI = 1.0, 1.2

# 公历年份 -> 干支索引：1984 为甲子
GZ_BASE_YEAR = 1984


def year_ganzhi(y):
    gi = (y - GZ_BASE_YEAR) % 60
    return GAN[gi % 10] + ZHI[gi % 12]


def month_ganzhi(y, m):
    """节气月干支：m=1 为寅月（立春起），五虎遁定月干。"""
    y_gz = year_ganzhi(y)
    yin_gan_idx = ((GAN.index(y_gz[0]) % 5) * 2 + 2) % 10
    return GAN[(yin_gan_idx + m - 1) % 10] + ZHI[(2 + m - 1) % 12]


def structure_sets(raw):
    """v0.1-g 封存口径：仅主线标题含「X成势」的命局，保持逐字不变。"""
    title = raw["blind_judgment"]["presentation"]["title"]
    dm_wx = raw["day_master"]["element"]
    m = re.search(r"([火土金水木][^成势]{0,4})成势", title)
    if not m:
        raise ValueError("无法从主线标题解析成势五行：" + str(title))
    C = set(m.group(1)) & set(WX)
    R = {dm_wx, [k for k, v in SHENG.items() if v == dm_wx][0]}
    P = set(WX) - C - R
    if not C or P & C or P & R:
        raise ValueError("三笔账划分无效：" + str((C, R, P)))
    return C, R, P, title


def _label_wx(label):
    """从引擎节点标签（如 '癸 · 日主'、'戌 · 食神'）首字提取五行。"""
    if not label:
        return set()
    ch = str(label).strip()[:1]
    if ch in GAN_WX:
        return {GAN_WX[ch]}
    if ch in ZHI_WX:
        return {ZHI_WX[ch]}
    return set()


def structure_sets_general(raw):
    """v0.2 泛化口径：非成势主线从引擎结构化节点推导 C（主导势力）。

    优先序（每一步均只取引擎事实层给出的五行，不臆造）：
      1) mainline.primary.book_party_projection.partyId（书本党势，如 book_party_金湿土）
      2) presentation.qishi_label（气势集中五行，如「水、木气势较集中」）
      3) presentation.actor / bridge 的节点干支五行（做功执行端）
      4) 五行原始分最高两行（优先排除日主与印比）
    R 仍为 {日主五行, 生我五行}，P = 其余五行；允许 C∩R 重叠并显式标注。
    """
    bj = raw["blind_judgment"]
    pr = bj["presentation"]
    title = pr["title"]
    dm_wx = raw["day_master"]["element"]
    R = {dm_wx, [k for k, v in SHENG.items() if v == dm_wx][0]}
    primary = (bj.get("mainline") or {}).get("primary") or {}
    party = ((primary.get("book_party_projection") or {}).get("partyId") or "")
    basis = ""

    C = set(party) & set(WX)
    if C:
        basis = "book_party:" + party
    if not C:
        qs = pr.get("qishi_label") or ""
        C = set(qs) & set(WX)
        if C:
            basis = "qishi:" + qs
    if not C:
        C = _label_wx((pr.get("actor") or {}).get("label")) | _label_wx((pr.get("bridge") or {}).get("label"))
        if C:
            basis = "actor/bridge:" + str((pr.get("actor") or {}).get("label"))
    if not C:
        score = raw["wu_xing_score"]
        ranked = sorted(WX, key=lambda w: -score[w])
        pref = [w for w in ranked if w not in R]
        C = set(pref[:2] if pref else ranked[:1])
        basis = "wu_xing_score:top2"
    P = set(WX) - C - R
    return C, R, P, title, basis


def make_delta(C, R, P):
    """由通用生克关系生成每个五行的 (dC, dR, dP) 系数。"""
    D = {}
    for w in WX:
        if w in C:
            dc = 1.2
            dr = sum(-0.2 if SHENG[r] == w else (-0.8 if KE[w] == r else 0.0) for r in R)
            dp = 0.0
        elif w in R:
            dr = 1.2
            dc = sum(-0.8 if KE[w] == c else 0.0 for c in C)
            dp = 0.0
        else:
            dp = 1.2
            dc = sum(-0.3 if SHENG[c] == w else 0.0 for c in C)
            dr = sum(0.3 if SHENG[w] == r else (-0.6 if KE[w] == r else 0.0) for r in R)
        D[w] = (round(dc, 3), round(dr, 3), round(dp, 3))
    return D


def apply(wx, weight, D):
    return tuple(round(weight * x, 3) for x in D[wx])


def gz_delta(gz, D):
    a = apply(GAN_WX[gz[0]], W_GAN, D)
    b = apply(ZHI_WX[gz[1]], W_ZHI, D)
    return tuple(round(x + y, 3) for x, y in zip(a, b))


def baseline(raw):
    try:
        C, R, P, title = structure_sets(raw)
        mode, basis = "v0.1-g-formation", "title:成势"
    except ValueError:
        C, R, P, title, basis = structure_sets_general(raw)
        mode = "v0.2-generalized"
    score = raw["wu_xing_score"]
    C0 = round(sum(score[w] for w in C), 3)
    R0 = round(sum(score[w] for w in R), 3)
    P0 = round(sum(score[w] for w in P), 3)
    B0 = R0 / (C0 + 0.5 * P0)
    # 部分命局日主五行本身就在成势队伍里（如「火燥土成势」而日主为火），
    # 此时 C 与 R 允许重叠，单独标注，不强行互斥。
    overlap = sorted(C & R)
    return {"C": C, "R": R, "P": P, "overlap": overlap, "title": title,
            "mode": mode, "basis": basis,
            "C0": C0, "R0": R0, "P0": P0, "B0": round(B0, 4),
            "self_score": raw["day_master_strength"]["self_score"],
            "D": make_delta(C, R, P)}


def yearly_rows(base, start_year, pillars, count=120):
    """逐年三笔账；大运每柱十年，干支五年分运由真一事实层给出，此处用整柱常量以复现 v0.1-g。"""
    C0, R0, P0, D = base["C0"], base["R0"], base["P0"], base["D"]
    rows = []
    for i, pillar in enumerate(pillars[:count // 10 + 1]):
        dy = gz_delta(pillar, D)
        for k in range(10):
            y = start_year + 10 * i + k
            if len(rows) >= count:
                break
            ly = gz_delta(year_ganzhi(y), D)
            dc, dr, dp = (round(dy[j] + ly[j], 3) for j in range(3))
            Cc, Rr, Pp = round(C0 + dc, 3), round(R0 + dr, 3), round(P0 + dp, 3)
            B = Rr / (Cc + 0.5 * Pp)
            rows.append({"year": y, "ganzhi": year_ganzhi(y), "dayun": pillar,
                         "dayun_index": i + 1, "C": Cc, "R": Rr, "P": Pp,
                         "B": round(B, 4), "dC": dc, "dR": dr, "dP": dp})
        if len(rows) >= count:
            break
    prev = base["B0"]
    for r in rows:
        r["dB"] = round(r["B"] - prev, 4)
        prev = r["B"]
    for i in range((len(rows) + 9) // 10):
        chunk = rows[i * 10:(i + 1) * 10]
        if not chunk:
            continue
        vals = sorted({x["B"] for x in chunk}, reverse=True)
        hi_cut = vals[min(1, len(vals) - 1)]
        lo_cut = vals[max(len(vals) - 2, 0)]
        for r in chunk:
            r["rank_in_dayun"] = 1 + sum(1 for v in vals if v > r["B"])
            r["tag"] = "大胆尝试" if r["B"] >= hi_cut - 1e-9 else (
                "小心求索" if r["B"] <= lo_cut + 1e-9 else "不急不躁")
    return rows


def monthly_rows(base, yearly, year):
    """某一公历年的 12 个节气月平衡度（同公式外推）。"""
    ry = next((r for r in yearly if r["year"] == year), None)
    if ry is None:
        raise ValueError("年份不在逐年表范围内：" + str(year))
    C0, R0, P0, D = base["C0"], base["R0"], base["P0"], base["D"]
    dy = gz_delta(ry["dayun"], D)
    ly = gz_delta(ry["ganzhi"], D)
    out = []
    for m in range(1, 13):
        gz = month_ganzhi(year, m)
        my = gz_delta(gz, D)
        dc, dr, dp = (round(dy[j] + ly[j] + my[j], 3) for j in range(3))
        Cc, Rr, Pp = round(C0 + dc, 3), round(R0 + dr, 3), round(P0 + dp, 3)
        B = Rr / (Cc + 0.5 * Pp)
        out.append({"year": year, "month": m, "ganzhi": gz,
                    "B": round(B, 4), "dC": dc, "dR": dr, "dP": dp})
    return _tag_monthly(out)


def _tag_monthly(out):
    vals = sorted({x["B"] for x in out}, reverse=True)
    hi_cut = vals[min(1, len(vals) - 1)]
    lo_cut = vals[max(len(vals) - 2, 0)]
    for r in out:
        r["rank"] = 1 + sum(1 for v in vals if v > r["B"])
        r["tag"] = "大胆尝试" if r["B"] >= hi_cut - 1e-9 else (
            "小心求索" if r["B"] <= lo_cut + 1e-9 else "不急不躁")
    return out


def monthly_rows_ext(base, yearly, year):
    """逐年表内有该年则原样复用；未起运/越界年份用同公式外推（未起运时大运增量为 0）。"""
    if any(r["year"] == year for r in yearly):
        return monthly_rows(base, yearly, year)
    C0, R0, P0, D = base["C0"], base["R0"], base["P0"], base["D"]
    dy = (0.0, 0.0, 0.0) if year < yearly[0]["year"] else gz_delta(yearly[-1]["dayun"], D)
    ly = gz_delta(year_ganzhi(year), D)
    out = []
    for m in range(1, 13):
        gz = month_ganzhi(year, m)
        my = gz_delta(gz, D)
        dc, dr, dp = (round(dy[j] + ly[j] + my[j], 3) for j in range(3))
        Cc, Rr, Pp = round(C0 + dc, 3), round(R0 + dr, 3), round(P0 + dp, 3)
        B = Rr / (Cc + 0.5 * Pp)
        out.append({"year": year, "month": m, "ganzhi": gz,
                    "B": round(B, 4), "dC": dc, "dR": dr, "dP": dp})
    return _tag_monthly(out)
