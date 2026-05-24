"""fig6f：配置为 configs/figures/fig6f.yaml（2.651 数据、宽 x / 大 y 量程、8 段高亮等）。绘图逻辑与 fig6e 共用。"""
from __future__ import annotations

from src.figures.fig6e import main as fig6e_main


def main() -> None:
    fig6e_main("configs/figures/fig6f.yaml")


if __name__ == "__main__":
    main()
