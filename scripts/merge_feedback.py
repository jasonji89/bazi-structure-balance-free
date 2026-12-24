# -*- coding: utf-8 -*-
"""汇总匿名反馈池（本地版的数据后台）。

从指定目录递归读取 feedback_*.json（兼容 review.html 下载与 collect_feedback.py 导出），
按 case_id 去重后输出 feedback_pool.json 与可读统计：
  整体正确 / 有年份不对的数量、逐年误报与漏报频次、高频争议年份。
不读取任何出生资料。
用法：python scripts/merge_feedback.py <输出根目录> [汇总文件路径]
"""
import collections
import glob
import json
import os
import sys
from datetime import datetime

OK = {"correct", "整体正确"}
BAD = {"partial_or_wrong", "有年份不对", "一般", "对不上", "说不清"}


def norm_verdict(v):
    if v in OK:
        return "correct"
    if v in BAD:
        return "wrong"
    return "unknown"


def main():
    if len(sys.argv) < 2:
        raise SystemExit("用法: python scripts/merge_feedback.py <目录> [汇总路径]")
    root = sys.argv[1]
    files = sorted(glob.glob(os.path.join(root, "**", "feedback_*.json"), recursive=True))
    by_id = {}
    for p in files:
        try:
            d = json.load(open(p, encoding="utf-8"))
            cid = d.get("case_id")
            if not cid:
                continue
            v = norm_verdict(d.get("verdict"))
            rec = {
                "case_id": cid, "verdict": v,
                "created_at": d.get("created_at") or d.get("collected_at"),
                "wrong_highlights": d.get("wrong_highlights", []),
                "wrong_pressures": d.get("wrong_pressures", []),
                "missed_highlights": d.get("missed_highlights", []),
                "missed_pressures": d.get("missed_pressures", []),
                "note": d.get("note", ""),
                "source_file": os.path.relpath(p, root),
            }
            # 同一档案多次反馈取信息量更大的一条（有纠错 > 整体正确）
            if cid not in by_id or (v == "wrong" and by_id[cid]["verdict"] != "wrong"):
                by_id[cid] = rec
        except Exception:
            continue

    recs = list(by_id.values())
    wrong_hi = collections.Counter()
    wrong_lo = collections.Counter()
    miss_hi = collections.Counter()
    miss_lo = collections.Counter()
    for r in recs:
        wrong_hi.update(r["wrong_highlights"])
        wrong_lo.update(r["wrong_pressures"])
        miss_hi.update(r["missed_highlights"])
        miss_lo.update(r["missed_pressures"])

    summary = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "unique_cases": len(recs),
        "correct": sum(1 for r in recs if r["verdict"] == "correct"),
        "wrong": sum(1 for r in recs if r["verdict"] == "wrong"),
        "unknown": sum(1 for r in recs if r["verdict"] == "unknown"),
        "wrong_highlight_years": dict(wrong_hi.most_common()),
        "wrong_pressure_years": dict(wrong_lo.most_common()),
        "missed_highlight_years": dict(miss_hi.most_common()),
        "missed_pressure_years": dict(miss_lo.most_common()),
        "records": recs,
        "privacy": "仅汇总匿名档案编号与自愿反馈，不含出生资料",
    }
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "feedback_pool.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print("POOL=" + dst)
    print("CASES=%d CORRECT=%d WRONG=%d" % (summary["unique_cases"], summary["correct"], summary["wrong"]))
    print("TOP_WRONG_HI=%s TOP_MISS_HI=%s" % (wrong_hi.most_common(5), miss_hi.most_common(5)))


if __name__ == "__main__":
    main()
