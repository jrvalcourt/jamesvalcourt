"""Render the CV from src/cv/cv.toml into HTML (for the /cv/ page) and LaTeX
(compiled to a PDF with Tectonic). Imported by build.py; stdlib only."""

import hashlib
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import cloudsync

REPO_ROOT = Path(__file__).resolve().parent.parent
CV_DIR = REPO_ROOT / "src" / "cv"
CV_DATA = CV_DIR / "cv.toml"
CV_TEMPLATE = CV_DIR / "cv.tex"
CACHE_DIR = REPO_ROOT / ".cache" / "cv"

PDF_NAME = "James_Valcourt_CV.pdf"
SITE_URL = "https://jamesvalcourt.com"


def load() -> dict:
    with CV_DATA.open("rb") as f:
        return tomllib.load(f)


# ---------------------------------------------------------------------------
# Inline markup: **me**, *italic*, [label](url)
# ---------------------------------------------------------------------------

_INLINE_RE = re.compile(r"\*\*(.+?)\*\*|\*(.+?)\*|\[([^\]]+)\]\(([^)\s]+)\)")


def _inline(text: str, fmt) -> str:
    out, pos = [], 0
    for m in _INLINE_RE.finditer(text):
        out.append(fmt.text(text[pos:m.start()]))
        bold, italic, label, url = m.groups()
        if bold is not None:
            out.append(fmt.bold(_inline(bold, fmt)))
        elif italic is not None:
            out.append(fmt.italic(_inline(italic, fmt)))
        else:
            out.append(fmt.link(_inline(label, fmt), url))
        pos = m.end()
    out.append(fmt.text(text[pos:]))
    return "".join(out)


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

# Named entities, to keep the generated HTML readable and in the site's style.
_HTML_ENTITIES = {
    "–": "&ndash;", "—": "&mdash;", "…": "&hellip;", "·": "&middot;",
    "’": "&rsquo;", "‘": "&lsquo;", "“": "&ldquo;", "”": "&rdquo;",
}


class _Html:
    @staticmethod
    def text(s):
        s = html.escape(s, quote=False)
        for ch, ent in _HTML_ENTITIES.items():
            s = s.replace(ch, ent)
        return s

    @staticmethod
    def bold(s):
        return f'<span class="cv-me">{s}</span>'

    @staticmethod
    def italic(s):
        return f"<em>{s}</em>"

    @staticmethod
    def link(s, url):
        return f'<a href="{html.escape(url)}">{s}</a>'


def _h(text: str) -> str:
    return _inline(text, _Html)


def _html_section(sec: dict) -> list[str]:
    i = " " * 16
    lines = [
        "        <section class=\"cv-section\">",
        f"            <h2>{_h(sec['title'])}</h2>",
        "            <div class=\"cv-body\">",
    ]
    kind = sec["kind"]
    if kind == "lede":
        lines.append(f'{i}<p class="cv-lede">{_h(sec["text"])}</p>')
    elif kind == "entries":
        for e in sec["entries"]:
            lines += [
                "",
                f'{i}<article class="cv-entry">',
                f'{i}    <div class="cv-entry-head">',
                f'{i}        <h3>{_h(e["title"])}</h3>',
                f'{i}        <span class="cv-dates">{_h(e["dates"])}</span>',
                f"{i}    </div>",
            ]
            if "role" in e:
                lines.append(f'{i}    <p class="cv-role">{_h(e["role"])}</p>')
            if "bullets" in e:
                lines.append(f'{i}    <ul class="cv-bullets">')
                lines += [f"{i}        <li>{_h(b)}</li>" for b in e["bullets"]]
                lines.append(f"{i}    </ul>")
            if "prose" in e:
                lines.append(f'{i}    <p class="cv-prose">{_h(e["prose"])}</p>')
            lines.append(f"{i}</article>")
        lines.append("")
    elif kind == "pubs":
        for g in sec["groups"]:
            lines += ["", f'{i}<h4 class="cv-subhead">{_h(g["heading"])}</h4>', f'{i}<ul class="cv-pubs">']
            lines += [f"{i}    <li>{_h(p)}</li>" for p in g["items"]]
            lines.append(f"{i}</ul>")
        lines.append("")
    elif kind == "awards":
        lines.append(f'{i}<ul class="cv-awards">')
        for a in sec["items"]:
            note = f' <em class="cv-note">({_h(a["note"])})</em>' if "note" in a else ""
            lines.append(f'{i}    <li><span class="cv-year">{_h(a["year"])}</span><span>{_h(a["text"])}{note}</span></li>')
        lines.append(f"{i}</ul>")
    elif kind == "terms":
        lines.append(f'{i}<dl class="cv-skills">')
        for n, t in enumerate(sec["items"]):
            if n:
                lines.append("")
            lines += [f"{i}    <dt>{_h(t['term'])}</dt>", f"{i}    <dd>{_h(t['text'])}</dd>"]
        lines.append(f"{i}</dl>")
    else:
        raise ValueError(f"{CV_DATA}: unknown section kind {kind!r}")
    lines += ["            </div>", "        </section>"]
    return lines


def render_html(cv: dict | None = None) -> str:
    """The masthead and sections, for the [[CV]] slot of src/pages/cv.html."""
    cv = cv or load()
    lines = [
        '        <header class="cv-masthead">',
        '            <div class="cv-masthead-text">',
        f"                <h1>{_h(cv['name'])}</h1>",
        f'                <p class="cv-tagline">{_h(cv["tagline"])}</p>',
        '                <ul class="cv-contact">',
        *[f"                    <li>{_h(c)}</li>" for c in cv["contact"]],
        "                </ul>",
        "            </div>",
        # Web page only: the PDF doesn't link to itself.
        f'            <a class="btn cv-pdf-link" href="/cv/{PDF_NAME}">',
        '                <svg width="16" height="16" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 3v9m0 0-3.5-3.5M10 12l3.5-3.5M4 15.5h12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        "                Download PDF",
        "            </a>",
        "        </header>",
    ]
    for sec in cv["sections"]:
        lines += [""] + _html_section(sec)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# LaTeX
# ---------------------------------------------------------------------------

_TEX_ESCAPES = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}
_TEX_RE = re.compile("|".join(re.escape(c) for c in _TEX_ESCAPES))


class _Tex:
    @staticmethod
    def text(s):
        return _TEX_RE.sub(lambda m: _TEX_ESCAPES[m.group()], s)

    @staticmethod
    def bold(s):
        return rf"\cvme{{{s}}}"

    @staticmethod
    def italic(s):
        return rf"\textit{{{s}}}"

    @staticmethod
    def link(s, url):
        if url.startswith("/") and not url.startswith("//"):
            url = SITE_URL + url
        url = url.replace("\\", "").replace("%", r"\%").replace("#", r"\#")
        if " " not in s:
            # A URL-like label (e.g. a DOI) has no spaces to break at; allow slashes.
            s = s.replace("/", r"/\allowbreak{}")
        return rf"\href{{{url}}}{{{s}}}"


def _t(text: str) -> str:
    return _inline(text, _Tex)


def _tex_section(sec: dict) -> list[str]:
    lines = ["", rf"\cvsection{{{_t(sec['title'])}}}"]
    kind = sec["kind"]
    if kind == "lede":
        lines.append(rf"\cvlede{{{_t(sec['text'])}}}")
    elif kind == "entries":
        for e in sec["entries"]:
            lines.append(rf"\cventry{{{_t(e['title'])}}}{{{_t(e['dates'])}}}")
            if "role" in e:
                lines.append(rf"\cvrole{{{_t(e['role'])}}}")
            if "bullets" in e:
                lines.append(r"\begin{cvbullets}")
                lines += [rf"  \item {_t(b)}" for b in e["bullets"]]
                lines.append(r"\end{cvbullets}")
            if "prose" in e:
                lines.append(rf"\cvprose{{{_t(e['prose'])}}}")
    elif kind == "pubs":
        for g in sec["groups"]:
            lines.append(rf"\cvsubhead{{{_t(g['heading'])}}}")
            lines += [rf"\cvpub{{{_t(p)}}}" for p in g["items"]]
    elif kind == "awards":
        for a in sec["items"]:
            note = rf" \cvnote{{({_t(a['note'])})}}" if "note" in a else ""
            lines.append(rf"\cvaward{{{_t(a['year'])}}}{{{_t(a['text'])}{note}}}")
    elif kind == "terms":
        lines += [rf"\cvterm{{{_t(t['term'])}}}{{{_t(t['text'])}}}" for t in sec["items"]]
    else:
        raise ValueError(f"{CV_DATA}: unknown section kind {kind!r}")
    return lines


def render_tex(cv: dict | None = None) -> str:
    cv = cv or load()
    body = [
        rf"\cvmasthead{{{_t(cv['name'])}}}{{{_t(cv['tagline'])}}}"
        + "{" + r"\cvsep ".join(_t(c) for c in cv["contact"]) + "}",
    ]
    for sec in cv["sections"]:
        body += _tex_section(sec)
    template = CV_TEMPLATE.read_text(encoding="utf-8")
    return (template
            .replace("%%PDF-TITLE%%", _Tex.text(f"{cv['name']} — CV"))
            .replace("%%PDF-AUTHOR%%", _Tex.text(cv["name"]))
            .replace("%%BODY%%", "\n".join(body)))


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def build_pdf(dest: Path, required: bool = False) -> bool:
    """Compile the CV to `dest`. Results are cached in .cache/cv/ by a hash of
    the LaTeX source, so unchanged builds are instant and byte-identical.
    Without Tectonic: raise if `required`, else warn and skip."""
    tex = render_tex()
    key = hashlib.sha256(tex.encode()).hexdigest()[:16]
    cached = CACHE_DIR / f"{key}.pdf"

    cloudsync.exclude(CACHE_DIR.parent)
    if not cached.exists():
        tectonic = shutil.which("tectonic")
        if not tectonic:
            msg = "tectonic not found (brew install tectonic); can't build the CV PDF"
            if required:
                raise RuntimeError(msg)
            print(f"WARNING: {msg} -- skipping it", file=sys.stderr)
            return False
        # Pin the embedded timestamps so the same source always yields the same bytes.
        epoch = int(max(CV_DATA.stat().st_mtime, CV_TEMPLATE.stat().st_mtime))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "cv.tex").write_text(tex, encoding="utf-8")
            result = subprocess.run(
                [tectonic, "--chatter", "minimal", "--outdir", tmp, "cv.tex"],
                cwd=tmp, capture_output=True, text=True,
                env={**os.environ, "SOURCE_DATE_EPOCH": str(epoch)},
            )
            if result.returncode != 0:
                (CACHE_DIR / "last-failed.tex").parent.mkdir(parents=True, exist_ok=True)
                (CACHE_DIR / "last-failed.tex").write_text(tex, encoding="utf-8")
                raise RuntimeError(
                    f"tectonic failed (source saved to {CACHE_DIR / 'last-failed.tex'}):\n"
                    f"{result.stdout}{result.stderr}")
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(tmp) / "cv.pdf", cached)

    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(cached, dest)
    return True


if __name__ == "__main__":
    # `python scripts/cv.py` prints the generated LaTeX, handy for debugging.
    print(render_tex())
