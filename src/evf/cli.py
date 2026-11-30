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

from evf.config import REPO_ROOT, get_settings
from evf.logging import configure_logging, get_logger
from evf.qa.probe import VideoSpec, check_video
from evf.schemas.course import load_course
from evf.schemas.lesson import Lesson
from evf.text.urdu import contains_urdu, normalize_urdu
from evf.timeline import (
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
) -> None:
    """Build frame-accurate render props (lesson + timeline) for Remotion."""
    s = get_settings()
    lesson = load_lesson(lesson_path)
    manifest = load_audio_manifest(audio) if audio else None
    tl = build_timeline(lesson, fps=s.fps, width=s.width, height=s.height, audio=manifest)
    props = RenderProps(lesson=lesson, timeline=tl)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(props.model_dump_json(indent=2), encoding="utf-8", newline="\n")
    typer.echo(
        f"{lesson.lesson_id}: {len(tl.scenes)} scenes, {tl.total_frames} frames "
        f"({format_timestamp(tl.duration_s)}) -> {out}"
    )
    for ch in tl.chapters:
        typer.echo(f"  {format_timestamp(ch.start_s)} {ch.title}")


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
        schema = model.model_json_schema(mode="validation")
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
) -> None:
    """Check a rendered MP4 against the delivery spec (1080p, 30 fps, H.264, AAC)."""
    s = get_settings()
    spec = VideoSpec(
        width=s.width,
        height=s.height,
        fps=s.fps,
        require_audio=require_audio,
        expected_duration_s=duration,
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


if __name__ == "__main__":
    app()
