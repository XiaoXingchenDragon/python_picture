# AI Plot PPT Template

这是一套面向论文/答辩图片制作的 Python + PowerPoint 工作流模板，目标是把“数据处理、作图脚本、统一样式、PPT 排版”分开管理。

## 主要约定

- 每张图对应一个脚本：`src/figures/fig*.py`
- 作图样式集中放在 `configs/plotting/`
- 单图参数集中放在 `configs/figures/`
- 通用读写、导出、样式函数放在 `src/common/`
- PPT 只负责排版，图片由 Python 脚本生成

## 不随仓库上传的内容

为避免泄露实验数据、仿真数据和论文产物，以下内容已在 `.gitignore` 中排除：

- `data/`
- `outputs/`
- `ppt/`
- `notebooks/`
- `.venv/`
- 压缩包、图片、PPT、PDF、Excel、CSV、仿真输出等生成文件

## 快速开始

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

运行单张图：

```bash
python src/figures/fig1a.py
```

重新生成全部图片：

```bash
python scripts/regen_all_figures.py
```

Windows 也可以运行：

```powershell
.\scripts\regen_all_figures.ps1
```

## 目录结构

```text
configs/     作图参数和样式配置
docs/        工作流和图像规范文档
prompts/     给 AI/Cursor 使用的提示词
scripts/     批处理、PPT 更新、数据整理脚本
src/         作图代码和通用函数
```

## 数据说明

本仓库只保存可复用的代码、配置和文档。运行作图前，需要在本地准备对应的数据目录和文件；具体路径由 `configs/paths.yaml` 以及各图的配置文件决定。
