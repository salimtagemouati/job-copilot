"""Render an escaped CV locally and return HTML when PDF support is unavailable."""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from jinja2 import Environment, FileSystemLoader

from config import settings
from models.schemas import ParsedJob, TailoredCV
from utils.logger import get_logger

logger = get_logger(__name__)

_TEMPLATES_DIR = Path(__file__).parent / "templates"
_jinja_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=True,
)

def _pdf_bytes(html: str) -> bytes | None:
    """Render without document scripts, network access or a persistent browser profile."""
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        return None

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(chromium_sandbox=True, timeout=15000)
            try:
                page = browser.new_page(java_script_enabled=False, offline=True, service_workers="block")
                page.route("**/*", lambda route: route.abort())
                page.set_content(html, timeout=10000)
                return page.pdf(
                    format="A4",
                    margin={"top": "10mm", "bottom": "10mm", "left": "12mm", "right": "12mm"},
                )
            finally:
                browser.close()
    except Error:
        logger.warning("Local PDF renderer unavailable. Saving HTML instead.")
        return None


def _make_filename(job: ParsedJob, ext: str) -> str:
    """
    Generates a clean filename: Company_Role_YYYY-MM-DD.ext

    Args:
        job: ParsedJob for naming
        ext: File extension (pdf or html)

    Returns:
        Sanitized filename string
    """
    date_str = datetime.now().strftime("%Y-%m-%d")
    company = "".join(c if c.isalnum() else "_" for c in job.company)[:20]
    role = "".join(c if c.isalnum() else "_" for c in job.role)[:20]
    return f"{company}_{role}_{date_str}_{uuid4().hex}.{ext}"


def render_cv_html(cv: TailoredCV, job: ParsedJob) -> str:
    """
    Renders the CV as an HTML string using Jinja2 template.

    Args:
        cv: TailoredCV data
        job: ParsedJob for context (company name, role, market)

    Returns:
        Rendered HTML string
    """
    template = _jinja_env.get_template("cv_template.html")
    html = template.render(cv=cv, job=job)
    return html


def export_pdf(cv: TailoredCV, job: ParsedJob) -> str:
    """Return a PDF when Chromium is installed, otherwise an HTML document."""
    output_dir = Path(settings.pdf_output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    html = render_cv_html(cv, job)
    pdf = _pdf_bytes(html)
    path = output_dir / _make_filename(job, "pdf" if pdf else "html")
    with path.open("xb") as output:
        output.write(pdf or html.encode("utf-8"))
    return str(path)
