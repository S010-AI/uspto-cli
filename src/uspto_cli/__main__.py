#!/usr/bin/env python3
"""
USPTO Patent API CLI - search US patent applications via the Open Data Portal API.

Usage:
    uspto query "mouse trap"
    uspto q "mouse trap"
    uspto app 19359801
    uspto docs 19359801
    uspto family 19359801

Config: API key at ~/.uspto_api_key (one line)

Install: cp uspto.py /usr/local/bin/uspto && chmod +x /usr/local/bin/uspto
"""

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error
from urllib.parse import quote

API_BASE = "https://api.uspto.gov/api/v1"
CONFIG_FILE = os.path.expanduser("~/.uspto_api_key")


def load_api_key():
    if not os.path.exists(CONFIG_FILE):
        print(f"Error: API key not found at {CONFIG_FILE}", file=sys.stderr)
        print("Create it with: echo '<your-key>' > ~/.uspto_api_key", file=sys.stderr)
        sys.exit(1)

    with open(CONFIG_FILE, "r") as f:
        key = f.read().strip()

    if not key:
        print(f"Error: API key not found at {CONFIG_FILE}", file=sys.stderr)
        sys.exit(1)

    return key


def _request(path, method="GET", json_body=None):
    url = API_BASE + path
    req = urllib.request.Request(url, headers={"x-api-key": load_api_key()})

    if json_body:
        data = json.dumps(json_body).encode("utf-8")
        req.data = data
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = {}
        try:
            body = json.loads(e.read().decode())
        except Exception:
            pass

        if e.code == 403 or "token" in (body.get("message", "") + body.get("detailedMessage", "")).lower():
            print(f"HTTP {e.code}: Missing Authentication Token - check ~/.uspto_api_key", file=sys.stderr)
        elif e.code == 404 and body:
            detail = body.get("detailedMessage", body.get("message", "Not Found"))
            msg = f"HTTP {e.code}: {detail}\n  (application may be non-public or not yet published)"
            print(msg, file=sys.stderr)
        else:
            msg = f"HTTP {e.code} {e.reason}"
            if body.get("message"):
                msg += f"\n  {body['message']}"
            print(msg, file=sys.stderr)
        sys.exit(1)

    except urllib.error.URLError as e:
        print(f"Connection error: {e.reason}", file=sys.stderr)
        sys.exit(1)


def _search(term, simplified=False, limit=25):
    if simplified:
        path = f"/patent/applications/search?q={quote(term)}&maxRecordsToReturn={limit}"
        data = _request(path)
        bag = data.get("patentFileWrapperDataBag", [])
        if isinstance(bag, list):
            render_results(bag, "Simplified Query (GET)")
        else:
            render_results(bag.get("itemSummaryList", []), "Simplified Query (GET)")
    else:
        payload = {
            "q": term,
            "filters": [{"name": "applicationMetaData.applicationTypeLabelName", "value": ["Utility"]}],
            "pagination": {"offset": 0, "limit": limit},
        }
        data = _request("/patent/applications/search", method="POST", json_body=payload)
        bag = data.get("patentFileWrapperDataBag", [])
        if isinstance(bag, list):
            render_results(bag, "Advanced Query (POST)")
        else:
            render_results(bag.get("itemSummaryList", []), "Advanced Query (POST)")


def _lookup(app_number):
    data = _request(f"/patent/applications/{app_number}")
    bag = data.get("patentFileWrapperDataBag", [])
    p = bag[0] if bag else {}
    if not p and data.get("message"):
        print(f"Application {app_number} not found: {data['message']}", file=sys.stderr)
        sys.exit(1)
    render_app_detail(p)


def _patent(patent_number):
    """Search for a granted patent by its number."""
    data = _request(f"/patent/applications/search?q={patent_number}&maxRecordsToReturn=5")
    bag = data.get("patentFileWrapperDataBag", [])
    if isinstance(bag, list) and bag:
        # Filter to only items that have this patent number
        for item in bag:
            md = item.get("applicationMetaData", {})
            if md.get("patentNumber") == str(patent_number):
                render_app_detail(item)
                return
        print(f"No patent found matching #{patent_number}")
    else:
        print(f"No results for patent search #{patent_number}")


def _docs(app_number):
    data = _request(f"/patent/applications/{app_number}/documents")
    count = data.get("count", 0)
    print(f"Application {app_number}: {count} document(s)\n{'-' * 64}")
    for doc in data.get("documentBag", [])[:20]:
        if not isinstance(doc, dict):
            continue
        code = doc.get("documentCodeDescriptionText", "?")
        ident = doc.get("documentIdentifier", "?")[:40]
        print(f"  [{code}] {ident}")

    if count > 20:
        print(f"\n  ... and {count - 20} more (total: {count})")


def _family(app_number):
    data = _request(f"/patent/applications/{app_number}")
    bag = data.get("patentFileWrapperDataBag", [])
    p = bag[0] if bag else {}
    md = p.get("applicationMetaData", {})

    app_id = p.get("applicationNumberText", app_number)
    print(f"Application {app_id}: {md.get('inventionTitle', 'N/A')[:100]}")
    print(f"  Applicant:      {md.get('firstApplicantName', 'N/A')}")
    print(f"  Status:         {md.get('applicationStatusDescriptionText', 'N/A')}")

    if md.get("patentNumber"):
        print(f"  Patent Number:  {md['patentNumber']}")
    if md.get("grantDate"):
        print(f"  Granted:        {md['grantDate']}")

    chain = p.get("parentContinuityBag", [])
    if not chain:
        print("\n  No continuity information found.")
        return

    entries = []
    for pc in chain:
        ctype = pc.get("claimParentageTypeCodeDescriptionText", "")
        parent_app = pc.get("parentApplicationNumberText", "?")
        parent_patent = pc.get("parentPatentNumber", "N/A")
        child_app = pc.get("childApplicationNumberText", app_id)
        filing = pc.get("parentApplicationFilingDate", "N/A")

        entry = f"App#{parent_app}"
        if parent_patent != "N/A":
            entry += f" (Patent #{parent_patent})"
        entry += f" -> {child_app} | Filed: {filing}"

        ref = ctype.strip() + ":" if ctype else "Continuity:"
        entries.append((filing, ref, entry))

    print(f"\n  Continuity Chain ({len(chain)} reference(s)):")
    for filing, ref, entry in sorted(entries, key=lambda x: x[0] if x[0] != "N/A" else ""):
        print(f"  {ref}")
        print(f"    {entry}")

    print()



def _clean_text(html):
    html = re.sub(r"<com:BoundaryDataReference[^>]*/>", "", html)
    html = re.sub(
        r"<com:OCRConfidenceData[^>]*?>(.*?)</com:OCRConfidenceData>", r"\1", html
    )
    html = re.sub(
        r"<uscom:OCRConfidenceData[^>]*?>(.*?)</uscom:OCRConfidenceData>", r"\1", html
    )
    html = re.sub(r"<com:[^>]+?>", "", html)
    html = re.sub(r"</com:[^>]+?>", "", html)
    html = re.sub(r"<uscom:[^>]+?>", "", html)
    html = re.sub(r"</uscom:[^>]+?>", "", html)
    return re.sub(r"\s+", " ", html).strip()


def _extract_abstract_from_xml(xml_text):
    paras = re.findall(
        r'<uscom:P\s+[^>]*?com:pNumber="(\d+)"[^>]*?>(.*?)</uscom:P>', xml_text, re.DOTALL
    )
    for num, body in paras:
        clean_body = _clean_text(body)
        if len(clean_body) > 20:
            return f"[Para {num}] {clean_body}"
    if paras:
        num, body = paras[0]
        return f"[Para {num}] {_clean_text(body)[:1500]}"
    return "(abstract not found)"


def _spec_doc_ident(app_number):
    docs_data = _request(f"/patent/applications/{app_number}/documents")
    for doc in docs_data.get("documentBag", []):
        if isinstance(doc, dict) and "Specification" in doc.get(
            "documentCodeDescriptionText", ""
        ):
            return doc.get("documentIdentifier", None)
    return None



def _download_text(app_number):
    spec_ident = _spec_doc_ident(app_number)
    if not spec_ident:
        return None, False

    xml_url = API_BASE + f"/download/applications/{app_number}/{spec_ident}/xmlarchive"
    req = urllib.request.Request(xml_url, headers={"x-api-key": load_api_key()})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read().decode("utf-8", errors="replace"), True
    except urllib.error.HTTPError:
        pass

    xml_url = API_BASE + f"/download/applications/{app_number}/{spec_ident}"
    req = urllib.request.Request(xml_url, headers={"x-api-key": load_api_key()})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            ct = resp.headers.get("Content-Type", "")
            if "xml" in ct.lower() or ".xml" in spec_ident.lower():
                return resp.read().decode("utf-8", errors="replace"), True
    except urllib.error.HTTPError:
        pass

    pdf_url = API_BASE + f"/download/applications/{app_number}/{spec_ident}.pdf"
    req = urllib.request.Request(pdf_url, headers={"x-api-key": load_api_key()})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            pdf_data = resp.read()
    except urllib.error.HTTPError as e:
        print(f"Failed to download spec (PDF): HTTP {e.code}", file=sys.stderr)
        return None, False

    import subprocess
    try:
        result = subprocess.run(
            ["pdftotext", "-layout", "-", "-"],
            input=pdf_data,
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout, False
    except Exception:
        pass

    try:
        result = subprocess.run(
            ["pandoc", "-f", "pdf", "-", "-t", "plain"],
            input=pdf_data,
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout, False
    except Exception:
        pass

    clean_num = re.sub(r"^0+", "", app_number)
    gp_url = f"https://patents.google.com/patent/US{clean_num}B2/en"
    try:
        import urllib.request as _urllib
        gp_req = _urllib.Request(gp_url, headers={"User-Agent": "Mozilla/5.0"})
        with _urllib.urlopen(gp_req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="replace")
        desc_match = re.search(
            r'<section[^>]*class="description"[^>]*>(.*?)</section>', html, re.DOTALL
        )
        if not desc_match:
            desc_match = re.search(
                r'<div[^>]*class="description"[^>]*>(.*?)</div>', html, re.DOTALL
            )
        if desc_match:
            text_content = re.sub(r"<[^>]+>", "", desc_match.group(1))
            text_content = " ".join(text_content.split()).strip()
            if len(text_content) > 50:
                return text_content, False
    except Exception:
        pass

    xml_url2 = (
        f"https://api.uspto.gov/api/v1/datasets/products/files/APPXML-SPLT/"
        f"2007/ipa070816/{clean_num}_20070191203.xml"
    )
    try:
        gp_req = urllib.request.Request(xml_url2, headers={"x-api-key": load_api_key()})
        with urllib.request.urlopen(gp_req, timeout=30) as resp:
            xml_data = resp.read().decode("utf-8", errors="replace")
        abstract_match = re.search(r"<abstract[^>]*>(.*?)</abstract>", xml_data, re.DOTALL)
        if abstract_match:
            text_content = re.sub(r"<[^>]+>", "", abstract_match.group(1))
            text_content = " ".join(text_content.split()).strip()[:500]
            return text_content, False
    except Exception:
        pass

    return None, False



def _abstract(app_number):
    text, is_xml = _download_text(app_number)
    if not text:
        print(f"Could not download specification for {app_number}", file=sys.stderr)
        sys.exit(1)

    data = _request(f"/patent/applications/{app_number}")
    bag = data.get("patentFileWrapperDataBag", [])
    p = bag[0] if bag else {}
    md = p.get("applicationMetaData", {})

    print(f"Application {app_number}: {md.get('inventionTitle', 'N/A')}")
    print("=" * 72)
    print()

    if is_xml:
        print(_extract_abstract_from_xml(text))
    else:
        paragraphs = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 50]
        if paragraphs:
            print(paragraphs[0][:1000])
        else:
            print(text[:800])


def _fulltext(app_number, cap=8000):
    spec_ident = _spec_doc_ident(app_number)
    if not spec_ident:
        print(f"No Specification document found for {app_number}", file=sys.stderr)
        sys.exit(1)

    xml_url = API_BASE + f"/download/applications/{app_number}/{spec_ident}/xmlarchive"
    req = urllib.request.Request(xml_url, headers={"x-api-key": load_api_key()})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            xml_text = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        print(f"Failed to download XML archive: HTTP {e.code}", file=sys.stderr)
        sys.exit(1)

    paras = re.findall(
        r'<uscom:P\s+[^>]*?com:pNumber="(\d+)"[^>]*?>(.*?)</uscom:P>', xml_text, re.DOTALL
    )

    total = len(paras)
    print(f"Application {app_number}: {total} paragraphs\n{'=' * 72}")

    written = 0
    for num, body in paras:
        cleaned = _clean_text(body)
        if not cleaned:
            continue
        if written + len(cleaned) > cap:
            break
        print(f"[Para {num}] {cleaned}")
        written += len(cleaned)

    if written >= cap:
        print("\n--- output capped at 8000 characters ---")



def render_results(results, label):
    if not results:
        print("No results found.")
        return

    total = len(results)
    print(f"[{label}] {total} result(s):\n")

    for idx, p in enumerate(results[:25]):
        md = p.get("applicationMetaData", {})
        app_number = p.get("applicationNumberText", "?")
        title = md.get("inventionTitle", "N/A")
        applicant = md.get("firstApplicantName", "N/A")
        filing = md.get("effectiveFilingDate", "N/A")
        status = md.get("applicationStatusDescriptionText", "N/A")
        patent_num = md.get("patentNumber", "")
        pub_num = md.get("earliestPublicationNumber", "")

        print(f"--- {idx+1} ---")
        print(f"  App#:    #{app_number}")
        if patent_num:
            print(f"  Patent:  #{patent_num}")
        if pub_num:
            print(f"  Pub#:    {pub_num}")
        print(f"  Title:   {title[:120]}")
        print(f"  Assignee:{applicant[:80]}")
        print(f"  Filed:   {filing} | Status: {status[:60]}")

        for ev in p.get("eventDataBag", []):
            ab = ev.get("abstractText")
            if ab:
                print(f"  Abstract:{ab[:300]}")
                break

        pn = pub_num.strip() or patent_num
        if pn and pn.replace("/", "").isdigit():
            print(f"  GP:      https://patents.google.com/patent/US{pn}")
        print()


    if total > 25:
        print(f"  ... {total - 25} more (use --limit N to return more)")

def render_app_detail(p):
    md = p.get("applicationMetaData", {})
    app_number = p.get("applicationNumberText", "N/A")

    print(f"Application #{app_number}: {md.get('inventionTitle', 'N/A')}")
    print("=" * 80)
    for label_key in [
        ("Applicant:", lambda d: d.get("firstApplicantName")),
        ("Inventor:", lambda d: d.get("firstInventorName")),
        ("Filed:", lambda d: d.get("effectiveFilingDate")),
        ("Grant Date:", lambda d: d.get("grantDate")),
        ("Status:", lambda d: d.get("applicationStatusDescriptionText")),
        ("Patent #:", lambda d: d.get("patentNumber")),
        ("Publication:", lambda d: d.get("earliestPublicationNumber")),
        ("Class:", lambda d: d.get("uspcSymbolText")),
    ]:
        val = label_key[1](md) if label_key[1](md) else "N/A"
        print(f"  {label_key[0]:16} {val}")

    for ev in p.get("eventDataBag", []):
        ab = ev.get("abstractText")
        if ab:
            print(f"\n  Abstract:")
            print(f"  {ab}\n")

    for pc in p.get("parentContinuityBag", []):
        ctype = pc.get("claimParentageTypeCodeDescriptionText", "")
        pp = pc.get("parentApplicationNumberText", "?")
        pt = pc.get("parentPatentNumber", "N/A")
        ch = pc.get("childApplicationNumberText", app_number)
        fd = pc.get("parentApplicationFilingDate", "N/A")

        line = f"  {ctype.strip()}:" if ctype else "  Continuity:"
        extra = (f" (Patent #{pt})" if pt != "N/A" else "")
        print(f"{line}\n    Parent:   App#{pp}{extra}")
        print(f"    Child:    {ch} | Filed: {fd}")
    print()

    pn = md.get("patentNumber", "").strip() or md.get("earliestPublicationNumber", "").strip()
    if pn:
        clean = pn.replace("/", "")
        if clean.isdigit():
            print(f"  Google Patents:")
            print(f"    https://patents.google.com/patent/US{pn}")



SUBCMD_HELP = """\\
query  - advanced POST search (recommended)
q      - simplified GET search
app    - look up application by number
docs   - list documents for an application
family - show parent/child continuity chain
"""


def main():
    parser = argparse.ArgumentParser(
        prog="uspto",
        description="USPTO Patent API CLI - search patent applications",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=SUBCMD_HELP,
    )

    sub = parser.add_subparsers(dest="command", help="commands")

    qp = sub.add_parser("query", aliases=["q2"], help="Advanced POST search")
    qp.add_argument("term", help='Search term, e.g. "mouse trap"')
    qp.add_argument("--limit", "-n", type=int, default=25,
                     help="Max results to return (default: 25)")

    sp = sub.add_parser("q", help="Simplified GET search")
    sp.add_argument("term", help="Simple search term")
    sp.add_argument("--limit", "-n", type=int, default=25,
                    help="Max results to return (default: 25)")

    ap = sub.add_parser("app", aliases=["lookup"], help="Lookup application metadata")
    ap.add_argument("number", help="Application number, e.g. 19359801")

    dp = sub.add_parser("docs", aliases=["documents"], help="List documents for application")
    dp.add_argument("number", help="Application number")

    fp = sub.add_parser("family", aliases=["chain"], help="Show parent/child chain")
    fp.add_argument("number", help="Application number")

    abp = sub.add_parser("abstract", aliases=["abs"], help="Extract full-text abstract")
    abp.add_argument("number", help="Application number, e.g. 19359801")

    ftp = sub.add_parser("fulltext", aliases=["ft"], help="Extract patent paragraph text")
    ftp.add_argument("number", help="Application number, e.g. 19359801")

    gtp = sub.add_parser("patent", help="Look up granted patent by patent number")
    gtp.add_argument("number", help="Patent number, e.g. 12376580 or 12114651")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command in ("query", "q2"):
        _search(args.term, simplified=False, limit=args.limit)
    elif args.command == "q":
        _search(args.term, simplified=True, limit=args.limit)
    elif args.command in ("app", "lookup"):
        _lookup(args.number)
    elif args.command in ("docs", "documents"):
        _docs(args.number)
    elif args.command in ("family", "chain"):
        _family(args.number)
    elif args.command in ("abstract", "abs"):
        _abstract(args.number)
    elif args.command in ("fulltext", "ft"):
        _fulltext(args.number)
    elif args.command == "patent":
        _patent(args.number)


if __name__ == "__main__":
    main()

