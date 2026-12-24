# 命局结构平衡对照 · 免费版（BaZi Structure Balance · Free Edition）

[![skills.sh](https://skills.sh/b/jasonji89/bazi-structure-balance-free)](https://skills.sh/jasonji89/bazi-structure-balance-free)

> 来试玩一下：一眼看到**今年之前**的人生起伏点，快来验证真假。
> 有错请猛烈抨击（开 Issue），对得上就继续看明年的 12 个月波浪表。

一个**完全离线、确定性计算**的五行结构平衡对照工具，基于开源排盘引擎
[ZHENYI-ORG/Mingli-AI](https://github.com/ZHENYI-ORG/Mingli-AI)（MIT）。

它不给你一个看不懂的比值，而是直接把已过年份分成三档，让你拿真实经历来对照：

- **大胆尝试**：结构阻力低、反制资源足
- **小心求索**：结构阻力高、反制资源弱
- **不急不躁**：两者之间

另外给出**明年 12 个节气月**的逐月波浪表（干支、近似公历区间、档位、B 值），
以及一个纯本地的交互反馈页 `review.html`：一键「整体正确」或勾选「有年份不对」。

> 三档只表示结构平衡度的**相对排序**，不是吉凶、财富量级或具体事件预测。

## 安装

### 方式一：Agent Skills CLI（推荐）

```bash
npx skills add jasonji89/bazi-structure-balance-free
```

安装后在 Claude Code / Codex / Cursor / WorkBuddy 等支持 Agent Skills 的宿主里直接调用。

### 方式二：手动使用

```bash
git clone https://github.com/jasonji89/bazi-structure-balance-free
cd bazi-structure-balance-free
python scripts/free_report.py \
  --birthday 1992-11-02 --time 16:20 --gender female \
  --longitude 113.26 --region 广州 --out ./output
```

打开 `./output/<case_id>_<时间>/review.html` 即为完整对照与反馈界面。

**环境**：Python 3 + Node.js 20+，无第三方依赖，运行期零联网。

## 输出内容

| 文件 | 说明 |
|---|---|
| `review.html` | 交互对照页：三档年份、逐月波浪卡片、一键反馈、匿名 JSON 下载（纯内联、零外链） |
| `report.md` | 文字报告：三档清单、按大运分段、明年 12 个月波浪表、四柱/十神/起运/结构诊断 |
| `feedback_form.md` | Markdown 反馈表单（可离线填写后由 `collect_feedback.py` 转匿名 JSON） |
| `yearly.csv` | 逐年三笔账与平衡度 B 值 |
| `footprint.json` | 匿名足迹：case_id、版本、封存哈希（不含出生资料） |
| `seal.json` / `raw_paipan.json` | 预测清单封存与原始排盘结果 |

## 三笔账与判据（公开口径）

- `C` = 主导势力（成势 / 主线所聚五行），`R` = 日主与生扶资源，`P` = 旁支压力
- 平衡度 `B = R / (C + 0.5P)`，逐年叠加流年干支与所在大运的通用生克增量（干 1.0、支 1.2）
- 每步大运 10 年内取最高两档为「大胆尝试」、最低两档为「小心求索」（同分并列全收）
- 计算模式在报告中显式标注：`v0.1-g-formation`（主线含「X成势」）与
  `v0.2-generalized`（其余主线，C 由引擎结构化节点推导）
- 月份级为同公式外推到 12 个节气月，**尚未经逐月回填校准**

## 反馈（最有价值的部分）

1. **开 Issue**：点 [New Issue](https://github.com/jasonji89/bazi-structure-balance-free/issues/new/choose)，
   选「结果对照反馈」，按模板填年份即可；**请勿写出生年月日时或真实姓名**。
2. **匿名 JSON**：在 `review.html` 里点「整体正确 / 有年份不对」后下载 JSON，作为附件上传到 Issue。

反馈只用于校准模型，不收集身份信息。

## 隐私

出生资料只在本地参与计算，不写入 `footprint.json` 与反馈 JSON；反馈只含匿名 `case_id`、
`prediction_seal_sha256` 与使用者主动勾选/填写的内容。全程零联网。

## 边界

仅供成年人的结构研究与自我对照，不构成吉凶断语、事件预测、投资/医疗/法律/情感建议；
月份级提醒为同公式外推，未经逐月回填校准。**免费版只开放明年 12 个月**；5 年 / 10 年逐月、
结构分型、病药路线与年度对账属于另建仓库的正式版，不在本包内。

## 致谢与许可

- 排盘引擎：[ZHENYI-ORG/Mingli-AI](https://github.com/ZHENYI-ORG/Mingli-AI)（MIT，本包内嵌编译产物并保留归属）
- 本包代码：MIT，见 [LICENSE](LICENSE)

## 版本

当前 **v1.2**（2026-12-24）。变更见 [CHANGELOG.md](CHANGELOG.md)。
