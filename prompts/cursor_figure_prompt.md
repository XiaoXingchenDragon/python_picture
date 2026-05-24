请基于这个项目模板为我生成一张新的科研图脚本，要求：

1. 新脚本放在 `src/figures/figXX.py`
2. 使用 `src/common/styles.py` 中的模板机制
3. 读取 `data/processed/` 中的数据
4. 输出到：
   - `outputs/figures/png/`
   - `outputs/figures/svg/`
   - `outputs/figures/pdf/`
   - `outputs/data_for_figures/`
5. 将本图信息追加到 `outputs/manifests/figure_index.csv`
6. 不要写死绝对路径
7. 代码应可直接运行
8. 图中字体、线宽、边距需与模板一致
9. 若是多子图，请优先封装成函数，避免主脚本过长
