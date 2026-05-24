from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
import platform
import re
from shutil import which
import subprocess
import sys
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET
import zipfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PPT_DEFAULT = PROJECT_ROOT / "ppt" / "template" / "20260427figures v1.pptx"
PNG_DIR_DEFAULT = PROJECT_ROOT / "outputs" / "figures" / "png"
MAP_DEFAULT = PROJECT_ROOT / "ppt" / "template" / "image_name_map.json"

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _slide_sort_key(name: str) -> int:
    base = os.path.basename(name)
    digits = "".join(ch for ch in base if ch.isdigit())
    return int(digits) if digits else 0


def _collect_ppt_picture_entries(pptx_path: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    with zipfile.ZipFile(pptx_path, "r") as zf:
        slides = [
            n
            for n in zf.namelist()
            if n.startswith("ppt/slides/slide") and n.endswith(".xml")
        ]
        slides.sort(key=_slide_sort_key)

        for slide_xml in slides:
            slide_idx = _slide_sort_key(slide_xml)
            rel_xml = f"ppt/slides/_rels/{os.path.basename(slide_xml)}.rels"
            rel_root = ET.fromstring(zf.read(rel_xml))
            rel_map = {
                rel.attrib.get("Id"): rel.attrib.get("Target", "")
                for rel in rel_root
                if rel.tag.endswith("Relationship")
            }

            root = ET.fromstring(zf.read(slide_xml))
            pics = root.findall(".//p:pic", NS)
            for pic in pics:
                c_nvpr = pic.find("p:nvPicPr/p:cNvPr", NS)
                name = c_nvpr.attrib.get("name", "") if c_nvpr is not None else ""
                descr = c_nvpr.attrib.get("descr", "") if c_nvpr is not None else ""
                blip = pic.find("p:blipFill/a:blip", NS)
                rid = (
                    blip.attrib.get(
                        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
                    )
                    if blip is not None
                    else None
                )
                if not rid:
                    continue
                target = rel_map.get(rid, "")
                if not target:
                    continue
                media_part = "ppt/" + target.replace("../", "")
                if media_part not in zf.namelist():
                    continue
                data = zf.read(media_part)
                xfrm = pic.find("p:spPr/a:xfrm", NS)
                off = xfrm.find("a:off", NS) if xfrm is not None else None
                ext = xfrm.find("a:ext", NS) if xfrm is not None else None
                entries.append(
                    {
                        "slide": slide_idx,
                        "shape_name": name,
                        "shape_descr": descr,
                        "media_part": media_part,
                        "sha256": _sha256_bytes(data),
                        "left": int(off.attrib.get("x", "0")) if off is not None else 0,
                        "top": int(off.attrib.get("y", "0")) if off is not None else 0,
                        "width": int(ext.attrib.get("cx", "0")) if ext is not None else 0,
                        "height": int(ext.attrib.get("cy", "0")) if ext is not None else 0,
                    }
                )
    return entries


def _collect_png_hashes(png_dir: Path) -> tuple[dict[str, str], dict[str, list[str]]]:
    fig_to_hash: dict[str, str] = {}
    hash_to_figs: dict[str, list[str]] = {}
    for png_path in sorted(png_dir.glob("*.png")):
        fig_name = png_path.name
        data = png_path.read_bytes()
        digest = _sha256_bytes(data)
        fig_to_hash[fig_name] = digest
        hash_to_figs.setdefault(digest, []).append(fig_name)
    return fig_to_hash, hash_to_figs


def _guess_name_from_text(text: str) -> str | None:
    s = text.strip()
    if not s:
        return None
    low = s.lower()
    if "fig" in low and ".png" in low:
        i = low.find("fig")
        j = low.find(".png", i)
        if j > i:
            return s[i : j + 4]
    return None


def build_mapping(
    pptx_path: Path, png_dir: Path, mapping_path: Path
) -> dict[str, str]:
    entries = _collect_ppt_picture_entries(pptx_path)
    _, hash_to_figs = _collect_png_hashes(png_dir)

    mapping: dict[str, str] = {}
    for e in entries:
        media = e["media_part"]
        if media in mapping:
            continue

        # Priority 1: explicit name/descr contains figXX.png
        name_guess = _guess_name_from_text(str(e.get("shape_name", "")))
        descr_guess = _guess_name_from_text(str(e.get("shape_descr", "")))
        for g in (name_guess, descr_guess):
            if g and (png_dir / g).exists():
                mapping[media] = g
                break
        if media in mapping:
            continue

        # Priority 2: hash unique match against current outputs png
        matched = hash_to_figs.get(e["sha256"], [])
        if len(matched) == 1:
            mapping[media] = matched[0]

    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    mapping_path.write_text(
        json.dumps(
            {
                "pptx": str(pptx_path),
                "png_dir": str(png_dir),
                "mapping": mapping,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return mapping


def load_mapping(mapping_path: Path) -> dict[str, str]:
    if not mapping_path.exists():
        return {}
    obj = json.loads(mapping_path.read_text(encoding="utf-8"))
    return dict(obj.get("mapping", {}))


def apply_updates(
    pptx_path: Path,
    png_dir: Path,
    mapping: dict[str, str],
    output_path: Path | None = None,
) -> tuple[int, int]:
    output = output_path or pptx_path
    replace_count = 0
    total = 0

    with zipfile.ZipFile(pptx_path, "r") as zin:
        parts = {n: zin.read(n) for n in zin.namelist()}

    for media_part, fig_name in mapping.items():
        total += 1
        png_path = png_dir / fig_name
        if media_part not in parts or not png_path.exists():
            continue
        parts[media_part] = png_path.read_bytes()
        replace_count += 1

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in parts.items():
            zout.writestr(name, data)

    return replace_count, total


def print_positions(pptx_path: Path) -> None:
    entries = _collect_ppt_picture_entries(pptx_path)
    print(f"Found {len(entries)} pictures in {pptx_path}")
    for e in entries:
        print(
            f"slide{e['slide']:02d} | {e['media_part']} | "
            f"x={e['left']} y={e['top']} w={e['width']} h={e['height']} | "
            f"name={e['shape_name']}"
        )


def _parse_versioned_name(p: Path) -> tuple[str, str, int] | None:
    """
    Parse filename pattern: YYYYMMDD + name + ' vX'.pptx
    Example: 20260427figures v1.pptx -> ('20260427', 'figures', 1)
    """
    m = re.match(r"^(\d{8})(.+)\sv(\d+)\.pptx$", p.name, flags=re.IGNORECASE)
    if not m:
        return None
    return m.group(1), m.group(2), int(m.group(3))


def _resolve_auto_version_output(pptx_path: Path) -> Path:
    """
    If today's date differs from latest version file's date, save to new v(X+1).
    Otherwise, overwrite current latest version file.
    """
    parsed = _parse_versioned_name(pptx_path)
    if parsed is None:
        return pptx_path
    _, family_name, _ = parsed
    candidates: list[tuple[int, str, Path]] = []
    for f in pptx_path.parent.glob("*.pptx"):
        p = _parse_versioned_name(f)
        if p is None:
            continue
        d, n, v = p
        if n == family_name:
            candidates.append((v, d, f))
    if not candidates:
        return pptx_path

    latest_v, latest_date, latest_file = max(candidates, key=lambda t: t[0])
    today = datetime.now().strftime("%Y%m%d")
    if today != latest_date:
        return pptx_path.parent / f"{today}{family_name} v{latest_v + 1}.pptx"
    return latest_file


def _ps_single_quoted(s: str) -> str:
    """Escape for PowerShell single-quoted literal."""
    return s.replace("'", "''")


def export_pptx_to_pdf(pptx_path: Path, *, pdf_path: Path | None = None) -> Path | None:
    """
    Export ``.pptx`` to ``.pdf`` next to the file (or ``pdf_path``).
    Windows: PowerPoint COM via PowerShell (需本机已安装 PowerPoint).
    其它系统：若 PATH 中有 ``soffice``，则用 LibreOffice 无界面转换。
    失败时返回 None（不抛异常）。
    """
    pptx_path = pptx_path.resolve()
    if not pptx_path.is_file():
        return None
    out = (pdf_path or pptx_path.with_suffix(".pdf")).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    if platform.system() == "Windows":
        sp = _ps_single_quoted(str(pptx_path))
        dp = _ps_single_quoted(str(out))
        ps = (
            "$ErrorActionPreference='Stop'; "
            "$app = New-Object -ComObject PowerPoint.Application; "
            "$app.Visible = 1; "
            "try { $app.WindowState = 2 } catch { } "
            "try { "
            f"$pres = $app.Presentations.Open('{sp}', 0, 0, 0); "
            f"$pres.SaveAs('{dp}', 32); "
            "$pres.Close(); "
            "} finally { "
            "$app.Quit() | Out-Null; "
            "[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) "
            "}"
        )
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
            if r.returncode == 0 and out.is_file():
                return out
            err = (r.stderr or r.stdout or "").strip()
            print(f"[ppt] PDF export failed (PowerPoint COM): {err or r.returncode}", file=sys.stderr)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"[ppt] PDF export failed: {e}", file=sys.stderr)
        return None

    soffice = which("soffice") or which("libreoffice")
    if not soffice:
        print("[ppt] PDF export skipped: install PowerPoint (Windows) or LibreOffice (soffice in PATH).", file=sys.stderr)
        return None
    try:
        subprocess.run(
            [
                soffice,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out.parent),
                str(pptx_path),
            ],
            capture_output=True,
            text=True,
            timeout=300,
            check=True,
        )
        # LibreOffice writes basename of input with .pdf
        lo_pdf = out.parent / f"{pptx_path.stem}.pdf"
        if lo_pdf.is_file():
            if lo_pdf.resolve() != out.resolve():
                lo_pdf.replace(out)
            return out
    except (OSError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as e:
        print(f"[ppt] PDF export failed (LibreOffice): {e}", file=sys.stderr)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Auto update ppt images by png filename mapping."
    )
    parser.add_argument("--pptx", type=Path, default=PPT_DEFAULT)
    parser.add_argument("--png-dir", type=Path, default=PNG_DIR_DEFAULT)
    parser.add_argument("--map", type=Path, default=MAP_DEFAULT)
    parser.add_argument(
        "--rebuild-map",
        action="store_true",
        help="Rebuild media->png mapping using metadata/hash matching.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write updated pptx to another file. If omitted, auto-version rule is applied.",
    )
    parser.add_argument(
        "--list-positions",
        action="store_true",
        help="Print all picture positions from pptx.",
    )
    parser.add_argument(
        "--no-pdf",
        action="store_true",
        help="Skip exporting a PDF next to the updated .pptx (default: export after update).",
    )
    args = parser.parse_args()

    if args.list_positions:
        print_positions(args.pptx)

    mapping = load_mapping(args.map)
    if args.rebuild_map or not mapping:
        mapping = build_mapping(args.pptx, args.png_dir, args.map)
        print(f"Mapping rebuilt: {len(mapping)} entries -> {args.map}")
    else:
        print(f"Mapping loaded: {len(mapping)} entries <- {args.map}")

    target = args.output or _resolve_auto_version_output(args.pptx)
    if target != args.pptx:
        print(f"Auto-version output: {target}")
    replaced, total = apply_updates(args.pptx, args.png_dir, mapping, target)
    print(f"Updated PPT: {target}")
    print(f"Replaced {replaced}/{total} mapped pictures.")
    if not args.no_pdf:
        pdf_out = export_pptx_to_pdf(target)
        if pdf_out:
            print(f"Exported PDF: {pdf_out}")


if __name__ == "__main__":
    main()
