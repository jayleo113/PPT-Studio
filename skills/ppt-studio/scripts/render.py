"""Unified rendering orchestrator: PowerPoint COM -> LibreOffice -> OpenXML preview."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

from openxml_preview import build_contact_sheet, render_pptx_preview


COM_SCRIPT = Path(__file__).resolve().parent / "powerpoint-com" / "render_com.ps1"
OVERFLOW_SCRIPT = Path(__file__).resolve().parent / "powerpoint-com" / "measure_overflow.ps1"


def render_deck(
    pptx_path: str | Path,
    out_dir: str | Path,
    width: int = 1920,
    height: int = 1080,
    prefer_com: bool = True,
    check_overflow: bool = False,
) -> dict:
    pptx_path = Path(pptx_path).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []

    if prefer_com and COM_SCRIPT.exists():
        try:
            proc = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(COM_SCRIPT),
                    "-PptxPath",
                    str(pptx_path),
                    "-OutDir",
                    str(out_dir),
                    "-Width",
                    str(width),
                    "-Height",
                    str(height),
                    "-ExportPdf",
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout.strip().splitlines()[-1])
                slides = sorted(out_dir.glob("slide-*.png"))
                contact = build_contact_sheet(slides, out_dir / "contact_sheet.png")
                data["contact_sheet"] = str(contact)
                data["warnings"] = warnings
                if check_overflow and OVERFLOW_SCRIPT.exists():
                    ov_proc = subprocess.run(
                        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(OVERFLOW_SCRIPT), "-PptxPath", str(pptx_path)],
                        capture_output=True,
                        text=True,
                        timeout=60,
                    )
                    if ov_proc.returncode == 0 and ov_proc.stdout.strip():
                        data["overflow"] = json.loads(ov_proc.stdout.strip().splitlines()[-1])
                        data["com_overflow_checked"] = True
                    else:
                        data["com_overflow_checked"] = False
                        warnings.append("未执行 COM BoundHeight 溢出实测 (COM overflow script failed)")
                else:
                    data["com_overflow_checked"] = False
                (out_dir / "render_manifest.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                return data
            warnings.append(f"PowerPoint COM unavailable: {(proc.stderr or proc.stdout).strip()[:240]}")
        except Exception as exc:
            warnings.append(f"PowerPoint COM exception: {exc}")

    if prefer_com or check_overflow:
        warnings.append("未执行 COM BoundHeight 溢出实测 (degraded without PowerPoint COM)")

    # Fallback: LibreOffice + pdftoppm if installed
    soffice = shutil.which("soffice")
    pdftoppm = shutil.which("pdftoppm")
    if soffice and pdftoppm:
        try:
            subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(pptx_path)], check=True, timeout=120)
            pdf_path = out_dir / f"{pptx_path.stem}.pdf"
            subprocess.run([pdftoppm, "-png", "-r", "150", str(pdf_path), str(out_dir / "slide")], check=True, timeout=120)
            slides = sorted(out_dir.glob("slide-*.png"))
            contact = build_contact_sheet(slides, out_dir / "contact_sheet.png")
            data = {
                "status": "ok",
                "renderer": "libreoffice-pdftoppm",
                "pptx": str(pptx_path),
                "out_dir": str(out_dir),
                "slide_count": len(slides),
                "slides": [str(p) for p in slides],
                "contact_sheet": str(contact),
                "warnings": warnings,
            }
            (out_dir / "render_manifest.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            return data
        except Exception as exc:
            warnings.append(f"LibreOffice fallback failed: {exc}")

    # Deterministic OpenXML High-Fidelity Preview
    data = render_pptx_preview(pptx_path, out_dir, width=width, height=height)
    data["warnings"] = warnings
    (out_dir / "render_manifest.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python -m engine.rendering.render <deck.pptx> <out_dir>")
        raise SystemExit(1)
    res = render_deck(sys.argv[1], sys.argv[2])
    print(json.dumps(res, indent=2, ensure_ascii=False))
