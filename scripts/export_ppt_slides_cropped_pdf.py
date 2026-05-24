"""
将指定 PPTX 的每一页导出为独立 PDF（FIG.1.pdf, …）与同像素的 PNG（FIG.1.png, …）；
PNG 与嵌入 PDF 的裁剪后位图尺寸一致。并裁剪竖直方向（上下）留白。
Windows 下通过 PowerPoint COM 导出高分辨率 PNG，再经 Pillow 裁剪、PyMuPDF 写入单页 PDF。

依赖：pip install pymupdf pillow
需安装 Microsoft PowerPoint（桌面版）。

用法:
  python scripts/export_ppt_slides_cropped_pdf.py --pptx "ppt/template/20260509figures v4.pptx"
  python scripts/export_ppt_slides_cropped_pdf.py --pptx path.pptx --out-dir outputs/my_export --width 4000
  # 默认按幻灯片版式自动算导出高度；若需固定像素框可加 --height 2250
"""

from __future__ import annotations

import argparse
import io
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _ps_single_quoted(s: str) -> str:
    return s.replace("'", "''")


def export_slide_pngs_windows_com(
    pptx_path: Path,
    out_dir: Path,
    *,
    scale_width: int,
    scale_height: int | None,
) -> int:
    """
    使用 PowerPoint 将每一张幻灯片导出为 PNG，文件名为 FIG.<页码>.png。
    scale_height 为 None 时按幻灯片版式宽高比与 scale_width 计算高度，避免固定 16:9 画布压扁内容。
    返回幻灯片数量；失败则抛 RuntimeError。
    """
    if platform.system() != "Windows":
        raise RuntimeError("当前仅实现 Windows + PowerPoint COM 逐页导出。")

    pptx_path = pptx_path.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    sp = _ps_single_quoted(str(pptx_path))
    od = _ps_single_quoted(str(out_dir))
    sw = int(scale_width)
    sh = int(scale_height) if scale_height is not None else None

    if sh is None:
        size_block = (
            f"$swPt = $pres.PageSetup.SlideWidth; "
            f"$shPt = $pres.PageSetup.SlideHeight; "
            f"$tw = {sw}; "
            "$th = [int][Math]::Round($shPt * $tw / $swPt); "
        )
    else:
        size_block = f"$tw = {sw}; $th = {sh}; "

    ps = (
        "$ErrorActionPreference='Stop'; "
        "$app = New-Object -ComObject PowerPoint.Application; "
        "$app.Visible = 1; "
        "try { $app.WindowState = 2 } catch { } "
        "try { "
        f"$pres = $app.Presentations.Open('{sp}', 0, 0, 0); "
        f"$n = $pres.Slides.Count; "
        f"{size_block}"
        f"for ($i = 1; $i -le $n; $i++) {{ "
        f"$fp = Join-Path '{od}' ('FIG.' + $i + '.png'); "
        f"$pres.Slides.Item($i).Export($fp, 'PNG', $tw, $th); "
        f"}} "
        "$pres.Close(); "
        "Write-Output $n; "
        "} finally { "
        "$app.Quit() | Out-Null; "
        "[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) "
        "}"
    )

    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()
        raise RuntimeError(f"PowerPoint 导出失败 (code={r.returncode}): {err}")

    # 最后一行应为幻灯片张数 $n（可能被换行包裹）
    tail = (r.stdout or "").strip().splitlines()
    n = 0
    for line in reversed(tail):
        line = line.strip()
        if line.isdigit():
            n = int(line)
            break
    if n <= 0:
        # 通过已生成文件推断
        pngs = sorted(out_dir.glob("FIG.*.png"))
        n = len(pngs)
    if n <= 0:
        raise RuntimeError("未检测到导出的 FIG.*.png 文件。")
    return n


def crop_vertical_whitespace(
    img,
    *,
    white_threshold: int = 250,
    margin_rows: int = 0,
):
    """裁剪图像上下方向（行）上接近纯白的区域。"""
    import numpy as np

    rgb = np.asarray(img.convert("RGB"), dtype=np.uint8)
    h, w, _ = rgb.shape
    if h == 0 or w == 0:
        return img
    # 行内所有像素 RGB 均 >= threshold 视为白行
    row_white = np.all(np.all(rgb >= white_threshold, axis=2), axis=1)
    nonwhite = np.flatnonzero(~row_white)
    if nonwhite.size == 0:
        return img
    y0 = int(nonwhite[0])
    y1 = int(nonwhite[-1]) + 1
    if margin_rows > 0:
        y0 = max(0, y0 - margin_rows)
        y1 = min(h, y1 + margin_rows)
    return img.crop((0, y0, w, y1))


def save_image_as_pdf_page(
    img,
    pdf_path: Path,
    *,
    dpi: float,
) -> None:
    """将 RGB 图像写入单页 PDF；用 Pixmap 嵌入并保持纵横比，避免整页拉伸。"""
    import fitz

    if img.mode != "RGB":
        img = img.convert("RGB")

    bio = io.BytesIO()
    img.save(bio, format="PNG", compress_level=3)
    png_bytes = bio.getvalue()

    pix = fitz.Pixmap(png_bytes)
    try:
        w_px, h_px = pix.width, pix.height
        w_pt = w_px * 72.0 / float(dpi)
        h_pt = h_px * 72.0 / float(dpi)
        doc = fitz.open()
        try:
            page = doc.new_page(width=w_pt, height=h_pt)
            rect = fitz.Rect(0, 0, w_pt, h_pt)
            page.insert_image(rect, pixmap=pix, keep_proportion=True)
            pdf_path.parent.mkdir(parents=True, exist_ok=True)
            doc.save(str(pdf_path), deflate=True)
        finally:
            doc.close()
    finally:
        pix = None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="PPTX 逐页导出为 PDF + 同像素 PNG，并裁掉上下白边（FIG.1.pdf / FIG.1.png …）。"
    )
    parser.add_argument(
        "--pptx",
        type=Path,
        required=True,
        help="输入的 .pptx 路径",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="输出目录（默认: outputs/ppt_slide_pdfs/<pptx文件名不含扩展名>）",
    )
    parser.add_argument(
        "--dpi",
        type=float,
        default=300.0,
        help="导出/写入 PDF 时采用的逻辑 DPI（用于 PNG→PDF 页面尺寸），默认 300",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=4000,
        help="PowerPoint 导出 PNG 的宽度（像素），默认 4000",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=None,
        help="PowerPoint 导出 PNG 的高度（像素）；默认按幻灯片版式与 --width 自动成比例",
    )
    parser.add_argument(
        "--white-threshold",
        type=int,
        default=250,
        help="判定为白色的 RGB 下限（0–255），默认 250",
    )
    parser.add_argument(
        "--pad-rows",
        type=int,
        default=2,
        help="裁剪后上下各保留的额外行数（像素），默认 2",
    )
    parser.add_argument(
        "--keep-png",
        action="store_true",
        help="另存未裁剪的整页 PNG 到输出目录下的 full_slides/（与裁剪后的 FIG.*.png 区分）",
    )
    args = parser.parse_args()

    try:
        import fitz  # noqa: F401
        from PIL import Image  # noqa: F401
    except ImportError as e:
        print("请先安装依赖: pip install pymupdf pillow", file=sys.stderr)
        raise SystemExit(1) from e

    from PIL import Image

    pptx_path = args.pptx.resolve()
    if not pptx_path.is_file():
        raise SystemExit(f"找不到文件: {pptx_path}")

    out_dir = args.out_dir
    if out_dir is None:
        safe = pptx_path.stem.replace(" ", "_")
        out_dir = PROJECT_ROOT / "outputs" / "ppt_slide_pdfs" / safe
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    tmp_png_dir = Path(tempfile.mkdtemp(prefix="ppt_png_"))
    n = 0

    try:
        n = export_slide_pngs_windows_com(
            pptx_path,
            tmp_png_dir,
            scale_width=args.width,
            scale_height=args.height,
        )
        print(f"已导出 {n} 张幻灯片 PNG（临时）-> {tmp_png_dir}")

        dpi_i = int(round(float(args.dpi)))

        for i in range(1, n + 1):
            png_path = tmp_png_dir / f"FIG.{i}.png"
            if not png_path.is_file():
                print(f"[warn] 缺少 {png_path.name}，跳过", file=sys.stderr)
                continue
            img = Image.open(png_path)
            cropped = crop_vertical_whitespace(
                img,
                white_threshold=args.white_threshold,
                margin_rows=args.pad_rows,
            )
            out_png = out_dir / f"FIG.{i}.png"
            rgb = cropped.convert("RGB")
            rgb.save(
                out_png,
                format="PNG",
                compress_level=3,
                dpi=(dpi_i, dpi_i),
            )
            pdf_path = out_dir / f"FIG.{i}.pdf"
            save_image_as_pdf_page(rgb, pdf_path, dpi=args.dpi)
            print(f"  -> {os.path.relpath(out_png, start=out_dir)}")
            print(f"  -> {os.path.relpath(pdf_path, start=out_dir)}")

        if args.keep_png:
            full_dir = out_dir / "full_slides"
            full_dir.mkdir(parents=True, exist_ok=True)
            for i in range(1, n + 1):
                p = tmp_png_dir / f"FIG.{i}.png"
                if p.is_file():
                    shutil.copy2(p, full_dir / f"FIG.{i}.png")

        for i in range(1, n + 1):
            p = tmp_png_dir / f"FIG.{i}.png"
            if p.is_file():
                p.unlink(missing_ok=True)
        try:
            tmp_png_dir.rmdir()
        except OSError:
            pass

    finally:
        pass

    print(f"完成。共 {n} 组 FIG.*.pdf + FIG.*.png（同像素），目录: {out_dir}")


if __name__ == "__main__":
    main()
