from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from validation_engine.models import ValidationResult


def render_html_report(
    run_id: str,
    results: list[ValidationResult],
    output_path: str | Path,
    template_dir: str | Path = "reports/templates",
) -> Path:
    output = Path(output_path)
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("regression_report.html.j2")
    failed = sum(1 for result in results if result.status != "passed")
    html = template.render(
        run_id=run_id,
        results=results,
        total=len(results),
        passed=len(results) - failed,
        failed=failed,
        pass_rate=round(((len(results) - failed) / max(len(results), 1)) * 100, 2),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    return output

