"""PPT-Studio CLI: Unified entrypoint for building, patching, rendering, and validating decks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.design.styles import get_style, list_styles
from engine.orchestration.orchestrator import ProjectOrchestrator, probe_capabilities
from engine.pptx.svg_adapter import compile_svgs_to_pptx
from engine.pptx.template_adapter import revise_single_slide
from engine.pptx.template_manager import inspect_template, patch_east_asian_fonts
from engine.rendering.render import render_deck
from validators.anti_ai_critic import analyze_anti_ai
from validators.narrative_validator import validate_narrative, validate_narrative_plan
from validators.qa_validator import run_qa
from validators.rubric_scorer import score_deck


def cmd_build(spec_path: Path, ds_path: Path | None, out_pptx: Path, ea_font: str | None) -> dict:
    builder = ROOT / "engine" / "pptx" / "builder.mjs"
    cmd = ["node", str(builder), "--spec", str(spec_path), "--out", str(out_pptx)]
    if ds_path:
        cmd.extend(["--design-system", str(ds_path)])
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)

    # Resolve EA font from design system if not explicitly passed
    if not ea_font and ds_path and ds_path.exists():
        ds_data = json.loads(ds_path.read_text(encoding="utf-8"))
        ea_font = ds_data.get("fonts", {}).get("ea_fallback", "Microsoft YaHei UI")
    patch_east_asian_fonts(out_pptx, ea_font or "Microsoft YaHei UI")
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main() -> None:
    parser = argparse.ArgumentParser(prog="ppt-studio", description="PPT-Studio Agent Toolchain CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Compile deck_spec.json -> .pptx")
    p_build.add_argument("--spec", required=True, type=Path)
    p_build.add_argument("--design-system", type=Path, default=None)
    p_build.add_argument("--out", required=True, type=Path)
    p_build.add_argument("--ea-font", default=None)

    p_render = sub.add_parser("render", help="Render .pptx -> slide PNGs + contact_sheet.png")
    p_render.add_argument("pptx", type=Path)
    p_render.add_argument("--out-dir", required=True, type=Path)
    p_render.add_argument("--no-com", action="store_true")

    p_qa = sub.add_parser("qa", help="Run engineering QA checks on .pptx")
    p_qa.add_argument("pptx", type=Path)

    p_anti = sub.add_parser("anti-ai", help="Run Anti-AI aesthetic checks on .pptx")
    p_anti.add_argument("pptx", type=Path)

    p_score = sub.add_parser("score", help="Run 100-point rubric evaluation")
    p_score.add_argument("pptx", type=Path)

    p_insp = sub.add_parser("inspect-template", help="Inspect .pptx/.potx masters and theme")
    p_insp.add_argument("pptx", type=Path)

    p_pipe = sub.add_parser("pipeline", help="Build + Render + QA + Anti-AI + Score")
    p_pipe.add_argument("--spec", required=True, type=Path)
    p_pipe.add_argument("--design-system", required=True, type=Path)
    p_pipe.add_argument("--out-dir", required=True, type=Path)
    p_pipe.add_argument("--name", default="deck")

    sub.add_parser("probe", help="Probe local Office COM, Node, Python, and rendering tools")

    p_create = sub.add_parser("create", help="Initialize a Phase 3 project manifest")
    p_create.add_argument("--project", required=True, type=Path)
    p_create.add_argument("--mode", default="autonomous", choices=["autonomous", "source-grounded", "research-augmented", "revision", "template-adaptation"])
    p_create.add_argument("--title", default="Untitled Presentation")
    p_create.add_argument("--audience", default="Executive & Technical Stakeholders")
    p_create.add_argument("--design-system", default="corporate-strategy")

    p_run = sub.add_parser("run", help="Execute Phase 3 DAG orchestrator on a project")
    p_run.add_argument("--project", required=True, type=Path)
    p_run.add_argument("--quality", default="standard", choices=["fast", "standard", "premium"])
    p_run.add_argument("--no-com", action="store_true")

    p_rev = sub.add_parser("revise", help="Revise a single slide in an existing .pptx preserving all others")
    p_rev.add_argument("--pptx", required=True, type=Path)
    p_rev.add_argument("--slide", required=True, type=int)
    p_rev.add_argument("--shape", required=True)
    p_rev.add_argument("--text", required=True)
    p_rev.add_argument("--out", type=Path, default=None)

    p_val = sub.add_parser("validate", help="Print latest Phase 3 build_manifest gates for a project")
    p_val.add_argument("--project", required=True, type=Path)

    p_styles = sub.add_parser("styles", help="List available Style A (magazine) & Style B (swiss) presets, or inspect one")
    p_styles.add_argument("--name", default=None, help="Optional style name to inspect full tokens")

    p_svg = sub.add_parser("svg-build", help="Compile SVG slides -> native DrawingML .pptx (+ optional notes/script, COM render & overflow check)")
    p_svg.add_argument("--project", required=True, type=Path)
    p_svg.add_argument("--svg-subdir", default="svg")
    p_svg.add_argument("--out", required=True, type=Path)
    p_svg.add_argument("--narrative", type=Path, default=None, help="Optional narrative_plan.json to validate, inject Speaker Notes, and export scripts")
    p_svg.add_argument("--render", action="store_true", help="Also render PNGs + contact_sheet via PowerPoint COM")
    p_svg.add_argument("--check-overflow", action="store_true", help="Run PowerPoint COM measure_overflow.ps1 after build")
    p_svg.add_argument("--no-com", action="store_true")

    p_plan = sub.add_parser("validate-plan", help="Run adversarial pre-SVG text audit on narrative_plan.json")
    p_plan.add_argument("--plan", required=True, type=Path)

    p_fit = sub.add_parser("fit", help="Fit slide count and spoken word budget for deck_type & duration")
    p_fit.add_argument("--type", required=True, choices=["political_civic", "academic_defense", "business_finance", "engineering_data", "tech_launch"])
    p_fit.add_argument("--minutes", required=True, type=float)

    args = parser.parse_args()

    if args.command == "build":
        res = cmd_build(args.spec, args.design_system, args.out, args.ea_font)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.command == "render":
        res = render_deck(args.pptx, args.out_dir, prefer_com=not args.no_com)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.command == "qa":
        print(json.dumps(run_qa(args.pptx), indent=2, ensure_ascii=False))
    elif args.command == "anti-ai":
        print(json.dumps(analyze_anti_ai(args.pptx), indent=2, ensure_ascii=False))
    elif args.command == "score":
        print(json.dumps(score_deck(args.pptx), indent=2, ensure_ascii=False))
    elif args.command == "inspect-template":
        print(json.dumps(inspect_template(args.pptx), indent=2, ensure_ascii=False))
    elif args.command == "pipeline":
        args.out_dir.mkdir(parents=True, exist_ok=True)
        out_pptx = args.out_dir / f"{args.name}.pptx"
        preview_dir = args.out_dir / "previews"
        spec_dir = args.spec.parent
        sb_path = spec_dir / "storyboard.json"
        brief_path = spec_dir / "argument_brief.json"
        is_sim = "scientific" in str(spec_dir).lower() or "flashsparse" in args.name.lower()
        narrative_res = validate_narrative(
            args.spec,
            storyboard_path=sb_path if sb_path.exists() else None,
            argument_brief_path=brief_path if brief_path.exists() else None,
            is_simulated_research=is_sim,
        )
        build_res = cmd_build(args.spec, args.design_system, out_pptx, None)
        render_res = render_deck(out_pptx, preview_dir)
        score_res = score_deck(out_pptx)
        report = {
            "narrative": narrative_res,
            "build": build_res,
            "render": render_res,
            "evaluation": score_res,
        }
        (args.out_dir / "pipeline_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif args.command == "probe":
        print(json.dumps(probe_capabilities(), indent=2, ensure_ascii=False))
    elif args.command == "create":
        args.project.mkdir(parents=True, exist_ok=True)
        manifest = {
            "schema_version": "1.0",
            "project_id": args.project.name,
            "title": args.title,
            "mode": args.mode,
            "quality_tier": "standard",
            "audience": args.audience,
            "scenario": "presentation",
            "language": "zh-CN",
            "slide_range": [6, 12],
            "aspect_ratio": "16:9",
            "allow_web_research": args.mode in ("autonomous", "research-augmented"),
            "design_system_id": args.design_system,
            "motion_mode": "restrained",
        }
        (args.project / "project_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
    elif args.command == "run":
        res = ProjectOrchestrator(args.project).run(quality=args.quality, no_com=args.no_com)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.command == "revise":
        res = revise_single_slide(args.pptx, args.slide, {args.shape: args.text}, args.out)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.command == "validate":
        bm_path = args.project / "build_manifest.json"
        if not bm_path.exists():
            raise SystemExit(f"No build_manifest.json found in {args.project}; run 'run' first.")
        print(bm_path.read_text(encoding="utf-8"))
    elif args.command == "styles":
        if args.name:
            t = get_style(args.name)
            print(json.dumps(t.__dict__, indent=2, ensure_ascii=False))
        else:
            print(json.dumps(list_styles(), indent=2, ensure_ascii=False))
    elif args.command == "fit":
        from engine.design.pacing import fit_deck_volume

        print(json.dumps(fit_deck_volume(args.type, args.minutes), indent=2, ensure_ascii=False))
    elif args.command == "validate-plan":
        res = validate_narrative_plan(args.plan)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        if res["status"] != "PASS":
            raise SystemExit(1)
    elif args.command == "svg-build":
        plan_path = args.narrative or (args.project / "narrative_plan.json")
        plan_audit = None
        if plan_path.exists():
            plan_audit = validate_narrative_plan(plan_path)
            if plan_audit["status"] != "PASS":
                print(json.dumps({"plan_audit": plan_audit}, indent=2, ensure_ascii=False))
                raise SystemExit(1)
        comp = compile_svgs_to_pptx(
            args.project,
            svg_subdir=args.svg_subdir,
            out_pptx=args.out,
            narrative_path=plan_path if plan_path.exists() else None,
        )
        result: dict = {"compile": comp}
        if plan_audit is not None:
            result["plan_audit"] = plan_audit
        if args.render and comp.get("status") == "ok":
            previews_dir = args.out.parent / "previews"
            result["render"] = render_deck(args.out, previews_dir, prefer_com=not args.no_com)
        if args.check_overflow and comp.get("status") == "ok" and not args.no_com:
            ps1 = ROOT / "engine" / "powerpoint-com" / "measure_overflow.ps1"
            ov = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1), "-PptxPath", str(args.out.resolve())],
                capture_output=True,
                text=True,
            )
            try:
                result["overflow"] = json.loads(ov.stdout.strip().splitlines()[-1])
            except Exception:
                result["overflow"] = {"status": "error", "raw": ov.stdout.strip(), "stderr": ov.stderr.strip()}
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
