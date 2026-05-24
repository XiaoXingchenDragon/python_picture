# 工作流规则

## 1. 数据规则
- `data/raw/` 中的数据只进不改
- 清洗后的数据写入 `data/processed/`
- 不要直接拿 `raw` 数据画最终图

## 2. 作图规则
- 每张图对应一个脚本：`src/figures/figXX.py`
- 每张图必须导出：`png + svg + pdf + xlsx`
- 每张图必须写入 manifest

## 3. 风格规则
- 只允许使用预设模板：`full_width` / `half_width` / `multipanel`
- PPT 中不要手工修改坐标轴、图例、数据点
- 若图内容要修改，必须回到 Python 改脚本

## 4. PPT 规则
- PPT 只做排版、标题、一句话结论、局部高亮
- 插图统一来自 `outputs/figures/`
- 需要交付数据时，可把对应 `xlsx` 作为附件或在页角标注数据文件名

## 5. 命名规则
- 图脚本：`fig07.py`
- 图片：`fig07.png`
- 数据：`fig07.xlsx`
- manifest 中标题也用 `fig07`
