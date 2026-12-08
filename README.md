# Book to 3D

A Codex harness for adapting chapters of *Genius Makers* into interactive 3D experiences. It provides chapter planning, a shared visual style, and a loop for building, playtesting, and reviewing each scene.

## Quick start

Open this repository as a local project in Codex. Tell it which chapter to build, which visual style to use, and where to find your copy of the book.

### macOS / Linux

```sh
./new-chapter.sh 2 --style archival --pdf ~/Downloads/genius-makers.pdf
cd chapters/ch02-promise
codex
```

### Windows (PowerShell)

Use the cross-platform Python initializer (no bash or `/dev/tty` required):

```powershell
python new-chapter.py 3 --style archival --pdf "C:\path\to\genius-makers.pdf"
cd chapters\ch03-rejection
codex
```

> **Windows tips**:
> - If you use the Codex CLI bundled with the Codex Desktop app, pass `--no-daemon` when launching from PowerShell.
> - P0 needs network access (for `npm` / Playwright and nested independent `codex exec` review sessions) and writes to `book-style/` during PK; if the default offline Windows sandbox blocks nested sessions or `git init`, launch with appropriate permissions (e.g. `-s danger-full-access -a on-request`) and explicitly set `-m <model>` if you want to control quota usage.

Paste the prompt from `START.md` into Codex. Follow progress in `HANDOFF.md` and `progress.html` inside the chapter folder.

Requires Codex, Node.js 20+, Python 3, Git, and either `pdftotext` or `pypdf`.
