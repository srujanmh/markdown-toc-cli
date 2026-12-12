# markdown-toc-cli

A dependency-free Python CLI that generates a GitHub-style table of contents for any Markdown file and keeps it up to date.

<!-- toc -->

- [Features](#features)
- [Usage](#usage)
  - [Print a TOC](#print-a-toc)
  - [Keep a TOC in the file](#keep-a-toc-in-the-file)
  - [Use it in CI](#use-it-in-ci)
  - [Options](#options)
- [Running the tests](#running-the-tests)
- [Tech](#tech)

<!-- tocstop -->

## Features

- Anchors match GitHub's rules: lowercase, punctuation dropped, spaces to dashes, Unicode letters kept
- Duplicate headings get `-1`, `-2` suffixes just like on GitHub
- Ignores headings inside fenced code blocks (```` ``` ```` and `~~~`)
- Supports ATX (`## Title`) and Setext (underlined) headings
- Strips inline links, code, bold and italics from TOC entries
- `--write` updates the TOC in place between markers; `--check` fails CI when it is stale
- Choose heading depth with `--min` / `--max` and the bullet with `--bullet`

## Usage

### Print a TOC

```bash
python mdtoc.py README.md
```

### Keep a TOC in the file

Add the markers where the TOC should go:

```markdown
<!-- toc -->
<!-- tocstop -->
```

Then run:

```bash
python mdtoc.py README.md --write
```

### Use it in CI

```bash
python mdtoc.py README.md --check   # exits 1 if the TOC is out of date
```

### Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--min N` | 2 | Shallowest heading level to include |
| `--max N` | 4 | Deepest heading level to include |
| `--bullet` | `-` | List bullet: `-`, `*` or `+` |
| `--write` | | Update the TOC between the markers in place |
| `--check` | | Exit 1 if the TOC is stale |

## Running the tests

```bash
python -m unittest discover -s tests
```

## Tech

Python 3.8+ standard library only (`argparse`, `re`, `unicodedata`, `unittest`).
