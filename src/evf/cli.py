"""`evf` command-line interface. Every GitHub Actions job calls into this CLI,
so the exact same commands work in CI and on a developer machine (for the
lightweight steps - rendering itself only ever runs in the cloud)."""

from __future__ import annotations

import io
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any

import typer
from pydantic import BaseModel
from pydantic.json_schema import JsonSchemaMode

from evf.config import REPO_ROOT, get_settings
from evf.generate.generator import GenerationError, LessonGenerator, build_brief, write_lesson
from evf.logging import configure_logging, get_logger
from evf.qa.probe import VideoSpec, check_video
from evf.qa.stills import contact_sheet, extract_stills, review_frames
from evf.render.assemble import assemble as assemble_chunks
from evf.render.assemble import sha256
from evf.render.plan import RenderGateError, prepare_render
from evf.review import render_review_sheet
from evf.schemas.course import LessonStatus, load_course
from evf.schemas.course_edit import set_lesson_status
from evf.schemas.lesson import Lesson
from evf.sources.fetch import (
    SourceFetchError,
    fetch_source,
    load_source,
    save_source,
    source_slug,
)
from evf.subtitles.cues import build_cues
from evf.text.urdu import contains_urdu, normalize_urdu
from evf.timeline import (
    OPENER_S,
    RenderProps,
    build_timeline,
    format_timestamp,
    load_audio_manifest,
)
from evf.validation import LessonLoadError, Severity, check_lesson, load_lesson

app = typer.Typer(no_args_is_help=True, help="WebPenter ERPNext Urdu Video Factory")
schema_app = typer.Typer(no_args_is_help=True, help="JSON Schema export")
app.add_typer(schema_app, name="schema")
log = get_logger("evf.cli")

DEFAULT_COURSE = REPO_ROOT / "content" / "course" / "course.yaml"
DEFAULT_SCHEMA_DIR = REPO_ROOT / "schemas"


@app.callback()
def _main() -> None:
    # Windows consoles default to cp1252, which cannot print Urdu.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper) and stream.encoding.lower() != "utf-8":
            stream.reconfigure(encoding="utf-8")
    s = get_settings()
    configure_logging(s.log_level, json_output=s.log_json)


@app.command()
def validate(
    paths: Annotated[list[Path], typer.Argument(exists=True, dir_okay=False)],
    strict: Annotated[bool, typer.Option(help="Treat warnings as errors.")] = False,
) -> None:
    """Validate lesson JSON files (schema + editorial checks)."""
    failed = False
    for path in paths:
        try:
            lesson = load_lesson(path)
        except LessonLoadError as exc:
            typer.secho(f"✗ {path}\n{exc.error}", fg="red", err=True)
            failed = True
            continue
        issues = check_lesson(lesson)
        errors = [i for i in issues if i.severity is Severity.ERROR]
        bad = bool(errors) or (strict and bool(issues))
        failed |= bad
        typer.secho(
            f"{'✗' if bad else '✓'} {path} ({lesson.lesson_id})", fg="red" if bad else "green"
        )
        for issue in issues:
            typer.echo(f"   {issue}")
    raise typer.Exit(1 if failed else 0)


@app.command()
def timeline(
    lesson_path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    out: Annotated[Path, typer.Option(help="Where to write render props JSON.")],
    audio: Annotated[Path | None, typer.Option(help="Audio manifest JSON.")] = None,
    burn_subtitles: Annotated[bool, typer.Option(help="Burn Urdu subtitles in.")] = False,
    opener: Annotated[bool, typer.Option(help="Start with the series opener.")] = True,
) -> None:
    """Build frame-accurate render props (lesson + timeline + cues) for Remotion."""
    s = get_settings()
    try:
        lesson = load_lesson(lesson_path)
    except LessonLoadError as exc:
        typer.secho(f"✗ {lesson_path}", fg="red", err=True)
        typer.echo(str(exc.error), err=True)
        raise typer.Exit(1) from exc
    manifest = load_audio_manifest(audio) if audio else None
    tl = build_timeline(
        lesson,
        fps=s.fps,
        width=s.width,
        height=s.height,
        audio=manifest,
        opener_s=OPENER_S if opener else 0.0,
    )
    props = RenderProps(
        lesson=lesson,
        timeline=tl,
        subtitles=build_cues(lesson, tl),
        burn_subtitles=burn_subtitles,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(props.model_dump_json(indent=2), encoding="utf-8", newline="\n")
    typer.echo(
        f"{lesson.lesson_id}: {len(tl.scenes)} scenes, {tl.total_frames} frames "
        f"({format_timestamp(tl.duration_s)}) -> {out}"
    )
    for ch in tl.chapters:
        typer.echo(f"  {format_timestamp(ch.start_s)} {ch.title}")


@app.command()
def review(
    lesson_path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    out: Annotated[
        Path | None, typer.Option(help="Defaults to REVIEW.md next to the lesson.")
    ] = None,
) -> None:
    """Write the human-readable script review sheet (Markdown) for a lesson."""
    s = get_settings()
    try:
        lesson = load_lesson(lesson_path)
    except LessonLoadError as exc:
        typer.secho(f"✗ {lesson_path}", fg="red", err=True)
        typer.echo(str(exc.error), err=True)
        raise typer.Exit(1) from exc
    tl = build_timeline(lesson, fps=s.fps, width=s.width, height=s.height)
    target = out or lesson_path.with_name("REVIEW.md")
    target.write_text(render_review_sheet(lesson, tl), encoding="utf-8", newline="\n")
    typer.echo(f"{lesson.lesson_id}: review sheet -> {target}")


@app.command()
def normalize(path: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """Rewrite a lesson file replacing Arabic look-alike letters with Urdu ones."""

    def walk(node: Any) -> Any:
        if isinstance(node, str):
            return normalize_urdu(node) if contains_urdu(node) else node
        if isinstance(node, list):
            return [walk(n) for n in node]
        if isinstance(node, dict):
            return {k: walk(v) for k, v in node.items()}
        return node

    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(
        json.dumps(walk(data), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    typer.echo(f"normalized {path}")


@app.command()
def course(path: Annotated[Path, typer.Option(exists=True)] = DEFAULT_COURSE) -> None:
    """Show the course catalogue and production status."""
    c = load_course(path)
    typer.secho(f"{c.series_title.en} — {c.series_title.ur}  (by {c.producer})", bold=True)
    for season in c.seasons:
        typer.echo(f"\nSeason {season.number:02d}: {season.title.en} | {season.title.ur}")
        for lesson in season.lessons:
            typer.echo(f"  {lesson.lesson_id}  [{lesson.status.value:<15}] {lesson.title.en}")


@schema_app.command("export")
def schema_export(
    out_dir: Annotated[Path, typer.Option(help="Output directory.")] = DEFAULT_SCHEMA_DIR,
) -> None:
    """Write JSON Schemas consumed by the TypeScript video engine and the LLM."""
    out_dir.mkdir(parents=True, exist_ok=True)
    models: dict[str, type[BaseModel]] = {"lesson": Lesson, "render-props": RenderProps}
    for name, model in models.items():
        target = out_dir / f"{name}.schema.json"
        # Lesson files are authored -> validation schema (defaults optional).
        # Render props are produced by us -> serialization schema (all fields present).
        mode: JsonSchemaMode = "validation" if model is Lesson else "serialization"
        schema = model.model_json_schema(mode=mode)
        target.write_text(
            json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        typer.echo(f"wrote {target}")


@app.command("qa-video")
def qa_video(
    path: Annotated[Path, typer.Argument()],
    duration: Annotated[float | None, typer.Option(help="Expected duration (s).")] = None,
    require_audio: Annotated[bool, typer.Option(help="Fail if no audio stream.")] = True,
    report: Annotated[Path | None, typer.Option(help="Write a JSON report here.")] = None,
    props: Annotated[
        Path | None, typer.Option(help="Render props JSON; expected duration comes from it.")
    ] = None,
) -> None:
    """Check a rendered MP4 against the delivery spec (1080p, 30 fps, H.264, AAC)."""
    s = get_settings()
    expected_frames = None
    if props is not None:
        tl = RenderProps.model_validate_json(props.read_text(encoding="utf-8")).timeline
        expected_frames = tl.total_frames
        if duration is None:
            duration = tl.duration_s
    spec = VideoSpec(
        width=s.width,
        height=s.height,
        fps=s.fps,
        require_audio=require_audio,
        expected_duration_s=duration,
        expected_frames=expected_frames,
    )
    result = check_video(path, spec)
    if report:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(asdict(result), indent=2), encoding="utf-8", newline="\n")
    typer.secho(
        f"{'✓' if result.ok else '✗'} {path} {result.facts}", fg="green" if result.ok else "red"
    )
    for failure in result.failures:
        typer.echo(f"   - {failure}")
    raise typer.Exit(0 if result.ok else 1)


@app.command("qa-stills")
def qa_stills(
    video: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    props: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    out: Annotated[Path, typer.Option(help="Output directory.")] = Path("qa-stills"),
) -> None:
    """Extract one review still per scene and a contact sheet from a rendered lesson."""
    render_props = RenderProps.model_validate_json(props.read_text(encoding="utf-8"))
    stills = extract_stills(video, render_props, out)
    sheet = contact_sheet(stills, out / "contact-sheet.jpg")
    typer.echo(f"{len(stills)} stills + {sheet}")


@app.command("review-frames")
def review_frames_cmd(
    props: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
) -> None:
    """Print one review frame per scene: `<NN>_<template>_<scene_id> <frame>` lines."""
    render_props = RenderProps.model_validate_json(props.read_text(encoding="utf-8"))
    for rf in review_frames(render_props):
        typer.echo(f"{rf.index:02d}_{rf.template}_{rf.scene_id} {rf.frame}")


@app.command("render-plan")
def render_plan(
    lesson_id: Annotated[str, typer.Argument(help="For example S02E01.")],
    out_dir: Annotated[Path, typer.Option(help="Where props/plan/chapters are written.")] = Path(
        "build/render"
    ),
    chunks: Annotated[int, typer.Option(min=1, max=8, help="Parallel render jobs.")] = 4,
    burn_subtitles: Annotated[
        bool, typer.Option(help="Burn Urdu subtitles in (off: captions ship as a YouTube track).")
    ] = False,
    allow_unapproved: Annotated[
        bool, typer.Option(help="Preview a script that is not approved yet.")
    ] = False,
    course_path: Annotated[Path, typer.Option("--course", exists=True)] = DEFAULT_COURSE,
    github_output: Annotated[
        Path | None, typer.Option(envvar="GITHUB_OUTPUT", help="Append the job matrix here.")
    ] = None,
) -> None:
    """Gate (approved + zero issues), build render props and split the render into chunks."""
    s = get_settings()
    try:
        plan = prepare_render(
            lesson_id,
            load_course(course_path),
            out_dir,
            chunks=chunks,
            burn_subtitles=burn_subtitles,
            fps=s.fps,
            width=s.width,
            height=s.height,
            allow_unapproved=allow_unapproved,
        )
    except (RenderGateError, LessonLoadError) as exc:
        typer.secho(f"✗ {lesson_id}: not rendered", fg="red", err=True)
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    matrix = json.dumps(plan.matrix(), separators=(",", ":"))
    if github_output:
        with github_output.open("a", encoding="utf-8") as fh:
            fh.write(f"matrix={matrix}\ntotal_frames={plan.total_frames}\n")
    typer.echo(
        f"{lesson_id}: {plan.total_frames} frames ({plan.duration}) in {len(plan.chunks)} chunk(s)"
    )
    for c in plan.chunks:
        typer.echo(f"  {c.name}: frames {c.frames_arg}")


@app.command()
def assemble(
    chunks: Annotated[list[Path], typer.Argument(exists=True, dir_okay=False)],
    out: Annotated[Path, typer.Option(help="Final MP4.")],
    manifest: Annotated[Path | None, typer.Option(help="Write a render manifest JSON.")] = None,
) -> None:
    """Join chunk renders (in the order given) into one MP4 without re-encoding."""
    assemble_chunks(chunks, out)
    digest = sha256(out)
    if manifest:
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(
            json.dumps(
                {
                    "file": out.name,
                    "bytes": out.stat().st_size,
                    "sha256": digest,
                    "chunks": [c.name for c in chunks],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
    typer.echo(f"{len(chunks)} chunk(s) -> {out} (sha256 {digest[:12]})")


@app.command("fetch-source")
def fetch_source_cmd(
    urls: Annotated[list[str], typer.Argument(help="Official documentation URLs.")],
    out_dir: Annotated[Path, typer.Option(help="Where fetched pages are saved.")] = Path(
        "build/sources"
    ),
) -> None:
    """Fetch official documentation pages as Markdown (saved as JSON, not committed)."""
    for url in urls:
        try:
            doc = fetch_source(url)
        except SourceFetchError as exc:
            typer.secho(f"✗ {exc}", fg="red", err=True)
            raise typer.Exit(1) from exc
        path = save_source(doc, out_dir)
        typer.echo(f"{doc.title} (updated {doc.updated or '?'}) -> {path}")


@app.command()
def generate(
    lesson_id: Annotated[str, typer.Argument(help="For example S02E02.")],
    duration: Annotated[int, typer.Option(help="Target length in seconds.")] = 360,
    effort: Annotated[str, typer.Option(help="Reasoning effort: low | medium | high")] = "medium",
    sources_dir: Annotated[Path, typer.Option(help="Cache of fetched pages.")] = Path(
        "build/sources"
    ),
    out_dir: Annotated[
        Path,
        typer.Option(help="Where report.json, transcript.jsonl and checkpoint.json are written."),
    ] = Path("build/generation"),
    resume: Annotated[
        Path | None,
        typer.Option(help="checkpoint.json of an earlier run: reuse its plan and finished scenes."),
    ] = None,
    force: Annotated[bool, typer.Option(help="Overwrite an existing lesson.")] = False,
    course_path: Annotated[Path, typer.Option("--course", exists=True)] = DEFAULT_COURSE,
) -> None:
    """Draft a lesson script with Groq from its official sources (status: script_draft).

    Every request and answer goes to transcript.jsonl, and progress to checkpoint.json
    after each finished scene, so a failed run can be resumed with --resume."""
    import datetime as dt

    s = get_settings()
    if effort not in ("low", "medium", "high"):
        typer.secho("✗ --effort must be low, medium or high", fg="red", err=True)
        raise typer.Exit(1)
    course_data = load_course(course_path)
    planned = course_data.find_lesson(lesson_id)
    if planned is None:
        typer.secho(f"✗ {lesson_id} is not in {course_path}", fg="red", err=True)
        raise typer.Exit(1)
    target = s.content_dir / "lessons" / lesson_id / "lesson.json"
    if target.exists() and not force:
        typer.secho(f"✗ {target} exists (use --force to replace it)", fg="red", err=True)
        raise typer.Exit(1)
    if s.groq_api_key is None:
        typer.secho("✗ GROQ_API_KEY is not set", fg="red", err=True)
        raise typer.Exit(1)

    docs = []
    for url in planned.source_urls:
        cached = sources_dir / f"{source_slug(str(url))}.json"
        doc = load_source(cached) if cached.exists() else fetch_source(str(url))
        save_source(doc, sources_dir)
        docs.append(doc)

    from groq import Groq

    from evf.generate.llm import GroqJSON, LLMError

    def log(msg: str) -> None:
        typer.echo(f"[{dt.datetime.now():%H:%M:%S}] {msg}")

    out_dir.mkdir(parents=True, exist_ok=True)
    transcript = out_dir / "transcript.jsonl"
    transcript.write_text("", encoding="utf-8")

    def record(entry: dict[str, object]) -> None:
        with transcript.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def save(checkpoint: dict[str, object]) -> None:
        (out_dir / "checkpoint.json").write_text(
            json.dumps(checkpoint, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    previous = None
    if resume is not None:
        if resume.exists():
            previous = json.loads(resume.read_text(encoding="utf-8"))
        else:
            log(f"resume: {resume} not found; starting from scratch")

    # max_retries=0: rate-limit waits are handled (and logged) by GroqJSON.
    client = Groq(api_key=s.groq_api_key.get_secret_value(), max_retries=0, timeout=180)
    llm = GroqJSON(
        client, model=s.llm_model, reasoning_effort=effort, tpm_limit=s.llm_tpm_limit, log=log
    )
    today = dt.date.today().isoformat()
    brief = build_brief(course_data, lesson_id, docs, today=today, duration_target_s=duration)
    started = dt.datetime.now()
    generator = LessonGenerator(llm, log=log, record=record, save=save)
    result = None
    error = None
    try:
        result = generator.generate(brief, resume=previous)
    except (GenerationError, LLMError) as exc:
        error = str(exc)

    summary = {
        "lesson_id": lesson_id,
        "provider": "groq",
        "model": llm.model,
        "effort": effort,
        "ok": bool(result and result.ok),
        "error": error,
        "resumed": previous is not None,
        "repairs": generator.repairs,
        "problems": result.problems if result else [],
        "warnings": result.warnings if result else [],
        "usage": asdict(llm.usage),
        "minutes": round((dt.datetime.now() - started).total_seconds() / 60, 1),
        "cost_usd": 0.0,  # Groq free plan
        "sources": [{"url": d.url, "updated": d.updated, "sha256": d.sha256} for d in docs],
    }
    (out_dir / "report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    typer.echo(json.dumps(summary, ensure_ascii=False, indent=2))
    if error is not None:
        typer.secho(f"✗ {error}", fg="red", err=True)
        raise typer.Exit(1)
    if result is None or not result.ok or result.lesson is None:
        typer.secho("✗ the draft still fails checks; nothing was written", fg="red", err=True)
        raise typer.Exit(1)

    path = write_lesson(result.lesson, s.content_dir)
    tl = build_timeline(result.lesson, fps=s.fps, width=s.width, height=s.height)
    path.with_name("REVIEW.md").write_text(
        render_review_sheet(result.lesson, tl), encoding="utf-8", newline="\n"
    )
    set_lesson_status(course_path, lesson_id, LessonStatus.SCRIPT_DRAFT)
    typer.secho(f"✓ {lesson_id} drafted -> {path} (status: script_draft)", fg="green")


if __name__ == "__main__":
    app()
