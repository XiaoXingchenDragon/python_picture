# 新图生成模板（极简）

> 用法：直接填写「待填写」一列。  
> 示例都放在 HTML 注释中，不会显示在预览里。  
> 画下一张图前，按“快速清空”一节一键清掉内容即可复用本页。

---

## 快速清空（先看这个）

1. 全文搜索：`[KEEP]`
2. 把每个 `[KEEP] ...` 后面的内容清空（保留 `[KEEP]` 标记本身）
3. 把 `figure_id` 改成新图号（如 `fig03`）

> 备注：`[KEEP]` 是“保留字段名”的锚点，方便你快速定位并清空旧值。

---

## 1) 基本信息

| 字段 | 待填写 |
|---|---|
| figure_id | `[KEEP]` |fig6e
| layout (`full_width` / `half_width` / `multipanel` / `inset_small` / `inset_mid` / `transparent_inset_mid` / `special_full_width_1`大 / `special_full_width_2`小 | `[KEEP]` |half_width
| title（可空） | `[KEEP]` |

<!-- 示例
figure_id: fig02
layout: half_width
title: ""
-->

---

## 2) 数据来源

| 字段 | 待填写 |
|---|---|
| data_file（相对路径） | `[KEEP]` |data\processed\silvaco\recombination\2.31.csv
| data_sheet（可空；单表填 data_sheet，多表填 data_sheets） | `[KEEP]` |
| 取哪些列作图 | `[KEEP]` | 所有列
| 是否需要先跑预处理脚本 | `[KEEP]` | 否

<!-- 示例
data_file: data/processed/von_frequency.xlsx
data_sheet: frequency
columns: bin_start / bin_end / frequency
preprocess: python src/data/von_freq.py
-->

---

## 3) 图与坐标轴

> 默认规则：如果无特殊指定，坐标轴宽度默认为线条的“标准宽度”（即与当前样式模板中的标准线宽一致）。

| 字段 | 待填写 |
|---|---|
| 图类型（line/bar/scatter/...） | `[KEEP]` | 折线图
| x_label | `[KEEP]` | Thickness (nm)
| x_range (min,max) | `[KEEP]` | (0.135,0.285)
| x_major_step | `[KEEP]` | 0.04
| x_minor_subdivisions | `[KEEP]` | 2
| y_label | `[KEEP]` | Recombination Rate (cm^-3*S^-1)
| y_range (min,max) | `[KEEP]` | (0,9E16)
| y_major_step | `[KEEP]` | 2E16
| y_minor_subdivisions | `[KEEP]` | 2
| 渐变白色角位置（`top_left` / `top_right` / `bottom_left` / `bottom_right`） | `[KEEP]` |top_right
| 特殊要求（对数轴/参考线/分色规则等） | `[KEEP]` | Recombination rate 蓝色， Trap state Recombination 黄色

<!-- 示例
type: bar (frequency histogram)
x_label: $V_{\mathrm{ON}}\,\mathrm{(V)}$
x_range: -0.05, 2.2
x_major_step: 0.5
x_minor_subdivisions: 5
y_label: $\\mathit{Freq.}\\,\\mathrm{(\\%)}$
y_range: 0, 30
y_major_step: 10
y_minor_subdivisions: 5
special: x=1.5 处点划线；Von<1.5 为黄色
-->

---

## 4) 出图执行

| 场景 | 命令 |
|---|---|
| 只跑当前图 | `python src/figures/figXX.py` |
| 全部重跑 | `python scripts/regen_all_figures.py` |
| Windows 全部重跑 | `.\scripts\regen_all_figures.ps1` |
| 自动监视重跑 | `python scripts/watch_figures.py` |

> 执行前建议：`PYTHONPATH` 指向项目根目录。

> 默认重跑规则：若**无特殊要求**且**未更换图片数据源**，重跑一律从 `outputs/data_for_figures` 中对应图号的数据开始；仅在你明确要求或确实更换数据源时，才回到 `data/processed`（或其它新数据）读取。

> 若 `data/processed` 目录重排后出现“找不到源数据”，默认按“文件名未改”在 `data/processed/**` 自动同名检索并重建链接（优先 hardlink，失败则复制），再继续重跑。

---

## 5) 本次完成记录（可选）

- [KEEP] 已生成：`outputs/figures/png/figXX.png`
- [KEEP] 已生成：`outputs/figures/pdf/figXX.pdf`
- [KEEP] 已生成：`outputs/data_for_figures/figXX.xlsx`
- [KEEP] 备注：``

# 新图生成表（自己填写 → 指导 `src/figures/figXX.py`）

按编号复制本页一节，改完后在脚本里落实在「与仓库文件的固定对应」一表。layout 只选 `full_width` / `half_width` / `multipanel` / `inset_small` / `inset_mid` / `transparent_inset_mid` / `special_full_width_1`(special full_width-1) / `special_full_width_2`(special full_width-2)；细到轴与刻度的量写在**图脚本**和 `configs/figures/figXX.yaml`（或等价常量），不塞进 `configs/plotting/*.yaml`。

---

## 元信息

| 项 | 填写 |
|----|------|
| 图号 `figure_id` | 例：`fig02` |
| 布局模板 `layout` | 例：`half_width` |
| 图题 `title`（可空，走 manifest / PPT） | |
| 预计脚本路径 | `src/figures/fig02.py` |
| 预计配置路径 | `configs/figures/fig02.yaml` |

---

## 数据

| 项 | 填写 |
|----|------|
| 主数据相对路径 | 例：`data/processed/von_frequency.xlsx` |
| 工作表 / 解析方式 | 例：sheet `frequency`；首行列名 |
| 作图用列与含义 | 例：`bin_start`+柱宽+`frequency` 画相对频率直方图 |
| 是否先跑预处理脚本 | 例：依赖 `src/data/von_freq.py` 时先执行 |

---

## 图类型

| 项 | 填写 |
|----|------|
| 类型简述 | 例：单 y、频率分布直方图（`bar`） |
| 特殊说明 | 例：对数 y、双 y、twinx、多曲线色见 `colors.yaml` |

---

## 轴与刻度

**次刻度（副刻度）**：在对应图脚本的 `create_figure(..., x_minor_subdivisions=, y_minor_subdivisions=)` 填写；数字含义与 `matplotlib` 的 `AutoMinorLocator(n)` 一致（将相邻两**主**刻间均分为 `n` 段，不是「刻痕条数」）。不写在 `configs/plotting/*.yaml`。

**主刻度**常用：`MultipleLocator(步长)` 或 `LogLocator`；在脚本里对 `ax` 设 `xlim/ylim` 与 `set_major_locator`。

**标题间距口令约定（重要）**：你说“y轴标题间距”时，默认对应变量 `ylabel_labelpad`；你说“x轴标题间距”时，默认对应变量 `xlabel_labelpad`。例如你说“y轴标题间距-2.5”，就按 `ylabel_labelpad: -2.5` 处理。

**mathtext 小抄**：轴名称遵循“**除单位外始终斜体**”（变量名/下标用 `\mathit{}`，单位及括号用 `\mathrm{}`）；量名+单位可优先用 `mathtext_italic_name_roman_unit`；若轴名里含**百分号**（%），在 mathtext 中须用 `\%`，例如 `r"$\mathit{Freq.}\,\mathrm{(\%)}$"`，勿把未转义的 `(...%)` 直接交给该辅助函数（见 `fig02`）。

**双色渐变白色角**：此选项专门控制背景双色渐变方向，其中“颜色1固定为白色”。可填写 `top_left` / `top_right` / `bottom_left` / `bottom_right`，默认 `top_left`；例如选 `top_left` 表示“左上白色 → 右下第二色”。

### X 轴

| 项 | 填写 |
|----|------|
| 轴含义（人话） | 例：Von 测量 |
| 量名+单位 `x_label` / mathtext | 例：`$V_{\mathrm{ON}}\,\mathrm{(V)}$` |
| 显示范围 (min, max) | 例：0, 2.2 |
| 主刻步长 | 例：0.5 |
| 次刻分段数 `x_minor_subdivisions` | 例：5 |

### Y 轴

| 项 | 填写 |
|----|------|
| 左 / 右 / 双轴 | 例：单左 y |
| 量名+单位 | 例：手写 mathtext `Freq. (%)`（见上） |
| 显示范围、主步长 | 例：若纵轴为「%」数值，0–30、步长 10（由 `frequency×100` 作图，见 `fig02`） |
| 次刻分段数 `y_minor_subdivisions` | 例：5 |
| 对数 / 工程倍率等 | 例：无；或见 `fig01` 的 `EngFormatter` |

---

## 风格与出图

| 项 | 填写 |
|----|------|
| 色 / 线型 引用 | 例：`read_yaml("configs/plotting/colors.yaml")` 的 `blue` |
| 线宽、透明度 | 与 `fig01` 一样从 `style` 取或按图设 |
| 导出 | 跑脚本后应生成 `outputs/figures/*/`、`outputs/data_for_figures/figXX.xlsx`、`outputs/manifests/figure_index.csv` |

---

## 自检清单

- [ ] 若新图要读 raw：先算进 `data/processed/`，**不要**在图脚本里直接改 `data/raw/`
- [ ] 子图/轴若改刻度：在**该图** `.py` 里设 `x_minor_subdivisions` / `y_minor_subdivisions`，不增加 layout 里写死项
- [ ] 轴名规则：除单位外始终斜体；含 `%` 的 mathtext 用 `\%`
- [ ] 执行：`$env:PYTHONPATH="<项目根>"; .\.venv\Scripts\python src\figures\figXX.py`（Windows）

---

## 与仓库文件的固定对应

| 你的填写 | 通常落在 |
|----------|----------|
| 主刻度范围与步长 | `configs/figures/figXX.yaml` 或 `main()` 局部常量 |
| 次刻分段数 | **仅** `src/figures/figXX.py` 的 `create_figure` 参数或顶部常量（如 `fig02` 的 `X_MINOR_SUBDIV`） |
| 全局字号、figsize、渐变底 | `configs/plotting/{layout}.yaml` |
| 色板 key | `configs/plotting/colors.yaml`（数值不改，只**引用** key） |

---

## 改完变量后出图

- **只改单张图**：`python src/figures/figXX.py`（`PYTHONPATH`=项目根）。  
- **改公共 layout 或要全部刷新**：`python scripts/regen_all_figures.py`，或 `.\scripts\regen_all_figures.ps1`（Windows）。  
- **自动监视**（改 `configs` / `src/figures` 后自动重跑全部图，终端常驻）：`python scripts/watch_figures.py`  
- 项目对 Cursor 的规则在 `.cursor/rules/figure-regeneration.mdc`，Agent 改配置或脚本后应**在本对话里执行**上述命令并确认 `outputs/figures` 已更新。
