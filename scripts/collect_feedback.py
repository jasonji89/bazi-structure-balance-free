# -*- coding: utf-8 -*-
"""把用户填好的 feedback_form.md 导出为匿名反馈 JSON。

只提取档案编号、整体结论、清单年份、四类纠错年份与可选一句话；
不读取 raw_paipan.json，不含姓名、出生日期或出生地点。
用法：python scripts/collect_feedback.py <feedback_form.md> [输出路径]
"""
import json
import os
import re
import sys
from datetime import datetime

MARK = re.compile(r"(?:[✓√✔xX1是Yy]|打勾|yes)", re.I)


def parse_years(s):
    return sorted({int(x) for x in re.findall(r"(?:19|20)\d{2}", s or "")})


def main():
    if len(sys.argv) < 2:
        raise SystemExit("用法: python scripts/collect_feedback.py <feedback_form.md> [out.json]")
    src = sys.argv[1]
    text = open(src, encoding="utf-8").read()
    m = re.search(r"档案编号：`([0-9a-f]{12})`", text)
    case_id = m.group(1) if m else "unknown"

    verdict = "未填写"
    for label in ["整体正确", "有年份不对"]:
        if re.search(r"\[[xX✓√]\]\s*" + label, text):
            verdict = label
            break

    def clause(pattern):
        mm = re.search(pattern, text)
        return mm.group(1).strip() if mm else ""

    def first_clause(*pats):
        for p in pats:
            v = clause(p)
            if v:
                return v
        return ""

    lists = {}
    for key, pats in [
        ("highlight_years", (r"\*\*2\. 大胆尝试年份清单\*\*：([^\n]+)", r"\*\*2\. 高光年份清单\*\*：([^\n]+)")),
        ("pressure_years", (r"\*\*3\. 小心求索年份清单\*\*：([^\n]+)", r"\*\*3\. 低谷年份清单\*\*：([^\n]+)")),
        ("wrong_highlights", (r"\|\s*被列为大胆尝试但实际不是\s*\|\s*([^|]*)\|", r"\|\s*被列为高光但实际不是\s*\|\s*([^|]*)\|")),
        ("wrong_pressures", (r"\|\s*被列为小心求索但实际不是\s*\|\s*([^|]*)\|", r"\|\s*被列为低谷但实际不是\s*\|\s*([^|]*)\|")),
        ("missed_highlights", (r"\|\s*清单没列、但实际应大胆尝试\s*\|\s*([^|]*)\|", r"\|\s*清单没列、但实际是高光\s*\|\s*([^|]*)\|")),
        ("missed_pressures", (r"\|\s*清单没列、但实际应小心求索\s*\|\s*([^|]*)\|", r"\|\s*清单没列、但实际是低谷\s*\|\s*([^|]*)\|")),
    ]:
        lists[key] = parse_years(first_clause(*pats))

    note = clause(r"\*\*5\. 一句话补充\*\*（可选，不必写隐私细节）：\s*\n\s*\n([^\n]+)")
    note = note.lstrip()
    if note.startswith("填完保存"):
        note = ""

    out = {
        "case_id": case_id,
        "collected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "verdict": verdict,
        **lists,
        "note": note,
        "privacy": "仅含匿名档案编号与用户自愿填写的反馈，不含出生资料",
    }
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(src)), "feedback_%s.json" % case_id)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("FEEDBACK=" + dst)
    print("VERDICT=%s WRONG_HI=%s WRONG_LO=%s MISS_HI=%s MISS_LO=%s" % (
        verdict, lists["wrong_highlights"], lists["wrong_pressures"],
        lists["missed_highlights"], lists["missed_pressures"]))


if __name__ == "__main__":
    main()
