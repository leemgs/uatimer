#!/usr/bin/env python3
"""Check the built elsarticle PDF against the submission constraints.

Verifies: abstract word count <= 250, keywords 1..7, highlights 3..5 bullets
each <= 85 chars, author-block consistency (Samsung/gmail 0, Sungkyunkwan and
leemgs@g.skku.edu present), undefined references/citations 0, overfull hboxes
0 in the LaTeX log, and writes results/pdf_submission_check.json.

Usage: tools/check_submission_pdf.py [--abstract file] [--highlights file]
"""
import argparse
import json
import os
import re
import sys

from pypdf import PdfReader

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def abstract_words(tex):
    ab = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S).group(1)
    simple = re.sub(r"\$[^$]*\$", "X", ab)
    simple = re.sub(r"\\[a-zA-Z]+\*?", " ", simple)
    simple = simple.replace("{", " ").replace("}", " ").replace("~", " ")
    simple = re.sub(r"[^A-Za-z0-9\-\'’./]+", " ", simple)
    return [w for w in simple.split() if any(c.isalnum() for c in w)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--abstract", default="paper/main.tex")
    ap.add_argument("--highlights", default="paper/highlights_micpro.txt")
    a = ap.parse_args()
    tex = open(os.path.join(ROOT, a.abstract)).read()
    words = abstract_words(tex)
    kw = re.search(r"\\begin\{keyword\}(.*?)\\end\{keyword\}", tex, re.S).group(1)
    keywords = [k.strip() for k in kw.split("\\sep") if k.strip()]
    hl_lines = [l[2:].strip() for l in open(os.path.join(ROOT, a.highlights))
                if l.startswith("- ")]
    hl_lens = [len(x) for x in hl_lines]
    reader = PdfReader(os.path.join(ROOT, "paper", "main.pdf"))
    pages = len(reader.pages)
    text = "\n".join((p.extract_text() or "") for p in reader.pages)
    lower = text.lower()
    log = open(os.path.join(ROOT, "paper", "main.log"), errors="replace").read()
    out = {
        "pages": pages,
        "abstract_words": len(words),
        "keywords": len(keywords),
        "keyword_list": keywords,
        "highlight_bullets": len(hl_lines),
        "highlight_lengths": hl_lens,
        "highlight_max_len": max(hl_lens) if hl_lens else 0,
        "samsung_in_pdf": lower.count("samsung"),
        "gmail_in_pdf": lower.count("gmail"),
        "sungkyunkwan_in_pdf": text.count("Sungkyunkwan"),
        "skku_email_in_pdf": text.count("leemgs@g.skku.edu"),
        "undefined_refs_or_cites": len(re.findall(r"undefined", log)),
        "overfull_hbox": log.count("Overfull"),
        "latex_errors": len(re.findall(r"^!", log, re.M)),
        "references": len(re.findall(r"^@", open(os.path.join(ROOT, "paper", "references.bib")).read(), re.M)),
    }
    out["checks"] = {
        "abstract_le_250": out["abstract_words"] <= 250,
        "keywords_1_to_7": 1 <= out["keywords"] <= 7,
        "highlights_3_to_5_and_le_85": 3 <= out["highlight_bullets"] <= 5 and out["highlight_max_len"] <= 85,
        "no_samsung": out["samsung_in_pdf"] == 0,
        "no_gmail": out["gmail_in_pdf"] == 0,
        "skku_present": out["sungkyunkwan_in_pdf"] >= 1 and out["skku_email_in_pdf"] >= 1,
        "no_undefined": out["undefined_refs_or_cites"] == 0,
        "no_overfull": out["overfull_hbox"] == 0,
        "no_latex_errors": out["latex_errors"] == 0,
    }
    out["all_pass"] = all(out["checks"].values())
    with open(os.path.join(ROOT, "results", "pdf_submission_check.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    sys.exit(0 if out["all_pass"] else 1)


if __name__ == "__main__":
    main()
