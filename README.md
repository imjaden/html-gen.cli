<p align="center">
  <a href="README.zh.md">🇨🇳</a> · <a href="README.md">🇬🇧</a>
</p>

<h1 align="center">html-gen</h1>

<p align="center">
  <a href="https://github.com/imjaden/html-gen.cli"><img src="https://github.com/favicon.ico" width="16" height="16" alt="GitHub"> GitHub</a>
  <span> · </span>
  <a href="https://pypi.org/project/html-gen-cli"><img src="https://pypi.org/static/images/favicon.35549fe8.ico" width="16" height="16" alt="PyPI"> PyPI</a>
</p>

> Markdown / JSON → self-contained single-file HTML. Zero dependencies.
>
> Dark theme, Chinese-first. Four template types: B-doc (TOC sidebar), A-table (search / sort / paginate), C-knowledge (tabs + sections), D-slide (h2 pages).
>
> html-gen is an independent tool — unrelated to the npm package "html-gen".

- [x] **Zero External Dependencies** — Python stdlib only; output is a self-contained single HTML file (CSS inlined)
- [x] **Four Template Types** — doc / table / knowledge / slide (`html-gen doc|table|knowledge|slide`)
- [x] **Rich Data Table** — search / multi-sort / pagination / column visibility / CSV export / batch ops / split preview / videos column
- [x] **Knowledge Base** — top tabs + sidebar sections + iframe/inline content, URL sync & state restore
- [x] **AI Agent Integration** — `html-gen prompt` ships project skills (usage docs for AI agents)
- [x] **Privacy by Default** — generated HTML carries no personal links unless you opt in (`--github-url` / `--home-url`)
- [x] **Favicon Injection** — default favicon injected into `<head>`; `--favicon <url>` overrides, empty string disables
- [x] **Issue Feedback Loop** — A-type tables carry a ✏️ button that opens a prefilled GitHub issue (field chosen from a dropdown; keys/first columns protected); `python3 scripts/countries-issue-sync.py` validates and writes accepted corrections back to the data JSON, rebuilds the page and commits exactly those two files (table-only `--feedback-repo`; `--no-commit` to opt out)

## Installation

```bash
pip install html-gen-cli        # installs `html-gen` (alias: `htmlgen`)
```

Or run from source (no install):

```bash
git clone https://github.com/imjaden/html-gen.cli
cd html-gen.cli
python3 html-gen.py version     # html-gen v3.7 (2026-11-28)
```

## Quick Start

```bash
# B — Markdown → document (TOC sidebar + reading)
html-gen doc -i report.md -o report.html

# D — Markdown → slide (h2 pages + keyboard nav)
html-gen slide -i slides.md -o slides.html

# A — JSON → data table
html-gen table -d data.json -o index.html

# C — JSON → knowledge base (top tabs + sidebar sections)
html-gen knowledge -d kb.json -g groups.json -o kb.html
```

## Commands

| Command | Description |
|:--|:--|
| `html-gen doc` | Markdown → B-type document |
| `html-gen slide` | Markdown → D-type slide |
| `html-gen table` | JSON → A-type data table |
| `html-gen knowledge` | JSON → C-type knowledge base |
| `html-gen version` | Show version (vX.Y + release date) |
| `html-gen help [topic]` | Overview + topic help (doc/slide/table/knowledge/prompt/demo) |
| `html-gen prompt [skill]` | Output project skills (AI-facing docs) |
| `html-gen demo list` | Demo index & registry |

> Output: `table`/`knowledge` `-o/--output` is **required** — pass CLI `-o` or a top-level JSON `output` field (both missing → error + exit 1)

> **Key spec — single source of truth**: every data-contract key (column attrs / column types / tabs /
> options / `options.feedback` / actions / videos / knowledge item & groups / URL state / CLI flags)
> is defined **only** in `html-gen help <type>` (implemented as `TEMPLATE_CONTRACT` in `html-gen.py`
> and guarded by `tests/test_help_contract.py`). Other documents reference it instead of copying key
> tables — copies drift.

## AI Interchange

```bash
html-gen prompt                   # list all skills (name + description)
html-gen prompt html-gen-table    # full usage guide for one skill
html-gen prompt html-gen-table --brief
html-gen prompt --json            # machine-readable envelope
```

### Read Online & curl Fetch (`--site`)

Generate the `prompts/` site (31 files) for GitHub Pages serving — C-type knowledge
portal + per-skill detail pages + plain-markdown/JSON-envelope downloads:

```bash
html-gen prompt --site                        # → prompts/ (repo root)
html-gen prompt --site --dir <path>           # output dir override
```

| File | URL | Content |
|:--|:--|:--|
| `prompts/index.html` | https://html-gen.cli.jaden.tech/prompts/ | HG Prompt 门户（5 tab: 表格（模板A）/文档（模板B）/知识库（模板C）/幻灯片（模板D）/通用 CLI; 纵向 指令 CLI/模板语法/使用案例） |
| `prompts/kb/{skill}.html` | https://html-gen.cli.jaden.tech/prompts/kb/{skill}.html | Per-skill doc detail page (×9) |
| `prompts/all.md` | https://html-gen.cli.jaden.tech/prompts/all.md | All 9 skills in one fetch |
| `prompts/{skill}.md` | https://html-gen.cli.jaden.tech/prompts/{skill}.md | Single skill plain markdown (body + references) |
| `prompts/{skill}.json` | https://html-gen.cli.jaden.tech/prompts/{skill}.json | Single skill JSON envelope (`{status,error,data}`) |

```bash
curl -s https://html-gen.cli.jaden.tech/prompts/                # knowledge portal
curl -s https://html-gen.cli.jaden.tech/prompts/kb/html-gen.html # skill detail
curl -s https://html-gen.cli.jaden.tech/prompts/all.md          # full collection
curl -s https://html-gen.cli.jaden.tech/prompts/html-gen.md     # one skill (markdown)
curl -s https://html-gen.cli.jaden.tech/prompts/html-gen.json   # one skill (JSON)
```

> Site artifacts strip YAML frontmatter (GitHub Pages serves them verbatim), so they
> differ from `html-gen prompt <skill>` terminal output (which keeps frontmatter) by
> that one section only. Never hand-edit `prompts/` — regenerate with `html-gen prompt --site`.
> `--site` is mutually exclusive with `skill` / `--brief` / `--json`.

## Data Directory

- `data/*.json` — source data (tables / knowledge bases)
- `demos/*.html` — generated artifacts (never hand-edit; regenerate from data)
- `templates/layout-*.html` / `templates/style-guide.css` — Layer-2 templates / Layer-1 CSS base

## Local Development

```bash
# preview (root landing page + demos)
python3 -m http.server 8089

# run tests (pytest-xdist, ~36s)
python3 -m pytest tests/ -q -n 4
```

## Testing

- Selenium headless Chrome regression suite (`tests/test_*.py`；用例计数见 V 层 `cache/metrics.json`，取数：`python3 -m pytest tests/ --collect-only -q | tail -1`)
- Every test asserts zero JS errors on page load
