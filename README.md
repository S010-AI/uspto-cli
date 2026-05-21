# uspto-cli

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![PyPI](https://img.shields.io/pypi/v/uspto-cli.svg)](https://pypi.org/project/uspto-cli/)

A command-line tool for searching U.S. patent applications and grants via the [USPTO Open Data Portal API](https://www.uspto.gov/learning-and-resources/open-data-mobility).

Search by keyword, look up individual applications, follow family chains, and extract abstracts or full-text from USPTO XML archives and Google Patents.

## Features

- **Keyword search** — simple (GET) and advanced (POST) queries against pending applications
- **Application lookup** — detailed metadata: applicant, inventors, filing dates, status, class codes
- **Document listing** — browse filings, communications, fee worksheets, and more
- **Family chains** — parent/child continuity relationships with chronological ordering
- **Abstract extraction** — pull abstracts from pending applications (XML archive) or granted patents (Google Patents fallback)
- **Full-text extraction** — numbered paragraphs from USPTO patent XML, capped output to avoid terminal overwhelm
- **Patent lookup** — find any granted patent by its number and trace back to the originating application
- **Zero dependencies** — pure Python 3 standard library, no pip packages required

## Installation

### via pipx (recommended)

```bash
pipx install uspto-cli
```

### via pip

```bash
pip install uspto-cli
```

This installs the `uspto` command globally with zero configuration.

### Legacy: single-file install

If you prefer to avoid pip altogether, clone the repo and add `src/uspto_cli/__main__.py` to your `$PATH`:

```bash
cp src/uspto_cli/__main__.py /usr/local/bin/uspto
chmod +x /usr/local/bin/uspto
```

### API Key

Store your USPTO API key in `~/.uspto_api_key` (single line, no whitespace). The key is free at the [USPTO Developer Portal](https://developer.uspto.gov/dps/):

```bash
echo '<your-api-key>' > ~/.uspto_api_key
```

## Usage

### Search applications

```bash
# Simplified keyword search (GET)
uspto q "mouse trap"

# Advanced search with field filters (POST)
uspto query "mouse trap"
```

### Look up an application by number

```bash
uspto app 19359801
```

### List documents for an application

```bash
uspto docs 19359801
```

### View the family / continuity chain

```bash
uspto family 19359801
```

### Extract an abstract

```bash
# Pending applications — pulls from USPTO XML archive
uspto abstract 19359801

# Granted patents — falls back to Google Patents if XML is unavailable
uspto abstract 18808253
```

### Extract full paragraph text

```bash
uspto fulltext 19359801
```

### Look up a granted patent by patent number

```bash
uspto patent 12376580
```

### Aliases

Several commands have short aliases:

| Long form        | Short form | Description                        |
| ---------------- | ---------- | ---------------------------------- |
| `query`          | —          | Advanced POST search               |
| `q`              | —          | Simplified GET search              |
| `app`            | `lookup`   | Application metadata lookup        |
| `docs`           | `documents`| Document listing                   |
| `family`         | `chain`    | Parent/child continuity chain      |
| `abstract`       | `abs`      | Abstract extraction                |
| `fulltext`       | `ft`       | Paragraph text extraction          |

## Requirements

- Python 3.8+
- [`pdftotext`](https://poppler.freedesktop.org/) — for converting image-based PDFs to text (optional, Google Patents fallback used when unavailable)

## How it works

The tool wraps the USPTO Open Data Portal API at `https://api.uspto.gov/api/v1/`. Key endpoints:

| Command      | Endpoint                                      |
| ------------ | --------------------------------------------- |
| search       | `/patent/applications/search`                 |
| lookup       | `/patent/applications/{number}`                |
| documents    | `/patent/applications/{number}/documents`      |
| abstract     | `/download/applications/{n}/{id}/xmlarchive`   |
| fulltext     | `/download/applications/{n}/{id}/xmlarchive`   |

For granted patents where the XML archive endpoint returns 404, the tool falls back to downloading the PDF and running `pdftotext`, then Google Patents HTML scraping if both fail.

## License

MIT — see [LICENSE](LICENSE) for details.
