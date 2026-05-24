# Python Picture Template

这是一个可以随时 clone 到本地、用于新项目绘图的空模板。仓库只保留可复用的绘图框架、样式配置、导出流程和一个端到端样例；具体论文或实验的 raw data 处理脚本不放在模板里。

## 设计定位

- `src/figures/` 放每张图的绘图入口。新项目可以复制 `example_line_plot.py` 作为起点。
- `configs/figures/` 放单图参数，例如坐标范围、标签、颜色 key、导出 ID。
- `configs/plotting/` 放通用版式、字体、线宽、颜色和导出 DPI。
- `src/common/` 放 agent 和人工作者都可以复用的 IO、样式、数据清理、导出工具。
- `outputs/`、`data/`、`ppt/` 等本地数据和生成产物默认不提交。

## 快速开始

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

运行样例图：

```bash
python src/figures/example_line_plot.py
```

重新生成所有图：

```bash
python scripts/regen_all_figures.py
```

Windows 也可以运行：

```powershell
.\scripts\regen_all_figures.ps1
```

## 端到端样例

模板保留 `src/figures/example_line_plot.py` 和 `configs/figures/example_line_plot.yaml`。这个样例演示了完整流程：

1. 读取 figure config 和 plotting style。
2. 生成一份小型模拟数据。
3. 使用 `src.common.data` 清理、分组和线性拟合。
4. 使用 `src.common.styles` 创建统一风格图。
5. 使用 `src.common.export.export_figure_bundle` 导出 PNG、SVG、PDF、Excel 和 manifest。

输出位置由 `configs/paths.yaml` 控制，默认写到 `outputs/` 下。

## 给后续 agent 的约定

- 不要把项目私有 raw data 清洗逻辑沉淀到模板；那类脚本应留在具体项目仓库或本地工作区。
- 如果某个绘图技巧具有复用价值，优先放到 `src/common/`，并保持函数名清晰、参数显式。
- 单图脚本应尽量薄：读取配置、准备数据、调用 common helper、导出。
- 新增 figure 时，优先复制样例文件，而不是修改 common 里的全局行为。

## 目录结构

```text
configs/
  figures/      单图参数
  plotting/     通用样式和颜色
docs/           工作流和样式说明
prompts/        给 AI/Cursor 使用的提示词
scripts/        批量重绘、PPT 图片更新等通用工具
src/
  common/       通用绘图、数据、导出工具
  figures/      每张图的入口脚本
```
