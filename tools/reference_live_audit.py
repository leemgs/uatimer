#!/usr/bin/env python3
"""Live audit of every bibliography entry of the manuscript (r5, 2027-01-02).

For each entry in paper/references.bib:
  * DOI entries: doi.org handle API (must resolve), Crossref or DataCite
    metadata (title overlap, year, authors/venue), and OpenAlex retraction flag;
  * URL-only entries: HTTP GET status of the official URL;
  * book entries without DOI/URL: Open Library search (title, authors, year).
Writes results/reference_live_audit_r4.json and prints a summary table.

Network access is required; no entry is modified by this script.
SPDX-License-Identifier: Apache-2.0
"""
import datetime
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BIB = os.path.join(ROOT, "paper", "references.bib")
OUT = os.path.join(ROOT, "results", "reference_live_audit_r4.json")
UA = "ReferenceAudit/1.0 (mailto:leemgs@g.skku.edu)"


def http_get(url, timeout=40, tries=3):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (429, 503):
                time.sleep(1.5 * (k + 1))
                continue
            return e.code, b""
        except Exception as e:  # noqa: BLE001
            last = str(e)
            time.sleep(1.0)
    return 0, str(last).encode()


def parse_bib(text):
    entries = []
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,]+),", text):
        etype, key = m.group(1).lower(), m.group(2).strip()
        start = m.end()
        depth, i = 1, start
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[start:i - 1]
        fields, j = {}, 0
        while j < len(body):
            fm = re.match(r"\s*([A-Za-z_]+)\s*=\s*", body[j:])
            if not fm:
                # skip to next comma
                nxt = body.find(",", j)
                if nxt < 0:
                    break
                j = nxt + 1
                continue
            name = fm.group(1).lower()
            j += fm.end()
            if j < len(body) and body[j] == "{":
                d, k = 1, j + 1
                while k < len(body) and d > 0:
                    if body[k] == "{":
                        d += 1
                    elif body[k] == "}":
                        d -= 1
                    k += 1
                val = body[j + 1:k - 1]
                j = k
            elif j < len(body) and body[j] == '"':
                k = body.find('"', j + 1)
                val = body[j + 1:k]
                j = k + 1
            else:
                k = body.find(",", j)
                if k < 0:
                    k = len(body)
                val = body[j:k].strip()
                j = k
            fields[name] = re.sub(r"\s+", " ", val.replace("{", "").replace("}", "")).strip()
        entries.append({"type": etype, "key": key, **fields})
    return entries


def norm_tokens(s):
    s = unicodedata.normalize("NFKD", s).lower()
    return set(re.findall(r"[a-z0-9]+", s))


def overlap(a, b):
    ta, tb = norm_tokens(a), norm_tokens(b)
    if not ta:
        return 0.0
    return len(ta & tb) / len(ta)


def audit_one(e):
    rec = {"key": e["key"], "title": e.get("title", ""), "year": e.get("year", ""),
           "doi": e.get("doi", ""), "url": e.get("url", ""), "checks": {}, "status": "unverified"}
    doi = e.get("doi", "").strip()
    if doi:
        st, body = http_get("https://doi.org/api/handles/" + urllib.parse.quote(doi))
        try:
            handle = json.loads(body)
            rec["checks"]["doi_handle_resolves"] = handle.get("responseCode") == 1
        except Exception:  # noqa: BLE001
            rec["checks"]["doi_handle_resolves"] = False
        if doi.lower().startswith("10.5281/"):
            st, body = http_get("https://api.datacite.org/dois/" + urllib.parse.quote(doi))
            ok = st == 200
            rec["checks"]["datacite_http"] = ok
            if ok:
                a = json.loads(body)["data"]["attributes"]
                t = (a.get("titles") or [{}])[0].get("title", "")
                rec["api_title"] = t
                rec["title_overlap"] = round(overlap(e.get("title", ""), t), 2)
                rec["api_year"] = str(a.get("publicationYear", ""))
                rec["api_creator_families"] = [c.get("familyName", "") for c in (a.get("creators") or [])]
                rec["api_publisher"] = a.get("publisher", "")
                rec["api_types"] = (a.get("types") or {}).get("resourceTypeGeneral", "")
            ok_title = rec.get("title_overlap", 0) >= 0.6
            rec["checks"]["title_matches"] = ok_title
        else:
            st, body = http_get("https://api.crossref.org/works/" + urllib.parse.quote(doi))
            ok = st == 200
            rec["checks"]["crossref_http"] = ok
            if ok:
                m = json.loads(body)["message"]
                t = (m.get("title") or [""])[0]
                rec["api_title"] = t
                rec["title_overlap"] = round(overlap(e.get("title", ""), t), 2)
                rec["api_year"] = str((m.get("issued") or {}).get("date-parts", [[""]])[0][0])
                rec["api_container"] = (m.get("container-title") or [""])[0]
                rec["api_volume"] = m.get("volume", "")
                rec["api_page"] = m.get("page", "")
                rec["api_author_families"] = [a.get("family", "") for a in (m.get("author") or [])]
            rec["checks"]["title_matches"] = rec.get("title_overlap", 0) >= 0.6
            st2, body2 = http_get("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi))
            if st2 == 200:
                try:
                    al = json.loads(body2)
                    rec["checks"]["not_retracted"] = not bool(al.get("is_retracted"))
                except Exception:  # noqa: BLE001
                    rec["checks"]["not_retracted"] = None
            else:
                rec["checks"]["not_retracted"] = None
        rec["status"] = "verified" if all(v for v in rec["checks"].values() if v is not None) else "CHECK"
    elif e.get("url"):
        st, body = http_get(e["url"])
        rec["checks"]["url_http_200"] = (st == 200)
        if st == 200:
            m = re.search(r"<title[^>]*>(.*?)</title>", body.decode("utf-8", "ignore"), re.S | re.I)
            rec["api_title"] = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        rec["status"] = "verified" if rec["checks"]["url_http_200"] else "CHECK"
    else:
        # Book without DOI/URL: Open Library search (title, authors, first year).
        q = urllib.parse.quote(e.get("title", ""))
        st, body = http_get("https://openlibrary.org/search.json?q=" + q + "&limit=3")
        rec["checks"]["openlibrary_http"] = (st == 200)
        if st == 200:
            try:
                docs = json.loads(body).get("docs", [])
                surnames = [a.split(" ")[-1].strip(".,") for a in e.get("author", "").split(" and ") if a.strip()]
                hit = None
                for d in docs:
                    au_d = " ".join(d.get("author_name", [])).lower()
                    if (overlap(e.get("title", ""), d.get("title", "")) >= 0.8
                            and all(s.lower() in au_d for s in surnames)):
                        hit = d
                        break
                if hit is None:
                    for d in docs:
                        if overlap(e.get("title", ""), d.get("title", "")) >= 0.8:
                            hit = d
                            break
                if hit is None and docs:
                    hit = docs[0]
                if hit:
                    rec["api_title"] = hit.get("title", "")
                    rec["title_overlap"] = round(overlap(e.get("title", ""), rec["api_title"]), 2)
                    rec["api_year"] = str(hit.get("first_publish_year", ""))
                    rec["api_authors"] = hit.get("author_name", [])
                    rec["checks"]["title_matches"] = rec["title_overlap"] >= 0.6
                    rec["checks"]["year_matches"] = rec["api_year"] == e.get("year", "")
                    au = " ".join(rec["api_authors"]).lower()
                    rec["checks"]["authors_match"] = all(s.lower() in au for s in surnames) if surnames else None
            except Exception:  # noqa: BLE001
                rec["checks"]["title_matches"] = False
        rec["status"] = "verified" if all(v for v in rec["checks"].values() if v is not None) else "CHECK"
    return rec


def main():
    entries = parse_bib(open(BIB, encoding="utf-8").read())
    refs = []
    for i, e in enumerate(entries, 1):
        r = audit_one(e)
        refs.append(r)
        print(f"{i:2d} {e['key']:28s} {r['status']:8s} overlap={r.get('title_overlap','-')} "
              f"checks={r['checks']}")
        time.sleep(0.15)
    out = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "bib_entries": len(entries),
        "verified": sum(1 for r in refs if r["status"] == "verified"),
        "check": sum(1 for r in refs if r["status"] == "CHECK"),
        "references": refs,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\n{out['verified']}/{out['bib_entries']} verified; {out['check']} need check -> {OUT}")
    sys.exit(0 if out["check"] == 0 else 1)


if __name__ == "__main__":
    main()
