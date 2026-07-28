#!/usr/bin/env python3
import sys
import re

# --- minimal BibTeX parser for common cases ---
# Supports entries like:
# @type{key,
#   author = {...},
#   title  = {...},
#   year   = {2024},
#   month  = jan
# }
#
# If your .bib is very complex (nested braces in fields, string macros, etc.),
# consider using a full BibTeX library. This simple parser usually works for "simple" .bib files.

ENTRY_RE = re.compile(r'@\w+\s*\{', re.IGNORECASE)

def read_entries(text):
    i = 0
    n = len(text)
    entries = []
    while True:
        m = ENTRY_RE.search(text, i)
        if not m:
            break
        # find the matching closing brace for this entry
        start = m.start()
        brace = 0
        in_entry = False
        j = m.end()  # position right after "@type{"
        in_entry = True
        # Count braces from the opening "{" that started the entry.
        # We assume that the "@type{" in regex ends right at "{", so brace should start at 1.
        brace = 1
        while j < n and in_entry:
            c = text[j]
            if c == '{':
                brace += 1
            elif c == '}':
                brace -= 1
                if brace == 0:
                    entries.append(text[start:j+1])
                    i = j+1
                    break
            j += 1
        else:
            break
    return entries

def strip_outer_braces(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == '{' and s[-1] == '}':
        # strip only one layer
        return s[1:-1].strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].strip()
    return s

def clean_value(v):
    v = v.strip()
    v = strip_outer_braces(v)
    # remove BibTeX newlines and extra whitespace
    v = re.sub(r'\s+', ' ', v)
    return v

def extract_fields(entry):
    # capture "field = value" where value is {...} or "..."
    # This is a heuristic; it assumes field values are not extremely nested.
    fields = {}
    # Remove the entry header and key part: up to first comma
    body = entry
    comma = body.find(',')
    if comma != -1:
        body = body[comma+1:]
    # find field assignments
    # value can be { ... } with possible nested braces (best-effort)
    # We'll parse by scanning for "name =" then reading a braced or quoted value.
    k = 0
    n = len(body)
    while k < n:
        # skip whitespace/newlines
        while k < n and body[k].isspace():
            k += 1
        # read field name
        start = k
        while k < n and (body[k].isalnum() or body[k] in ['_', '-']):
            k += 1
        if k == start:
            k += 1
            continue
        name = body[start:k].lower()

        # skip whitespace
        while k < n and body[k].isspace():
            k += 1
        if k >= n or body[k] != '=':
            continue
        k += 1  # skip '='
        while k < n and body[k].isspace():
            k += 1
        if k >= n:
            break

        # read value
        if body[k] == '{':
            brace = 1
            j = k + 1
            while j < n and brace > 0:
                if body[j] == '{':
                    brace += 1
                elif body[j] == '}':
                    brace -= 1
                j += 1
            raw = body[k:j]  # includes outer braces
            value = clean_value(raw)
            k = j
        elif body[k] == '"':
            j = k + 1
            while j < n and body[j] != '"':
                # naive, but good enough for many .bib files
                j += 1
            raw = body[k:j+1]
            value = clean_value(raw)
            k = j + 1
        else:
            # unbraced/unquoted value until comma or newline
            j = k
            while j < n and body[j] not in [',', '\n', '\r']:
                j += 1
            raw = body[k:j]
            value = clean_value(raw)
            k = j

        fields[name] = value

    return fields

def month_from_text(month):
    # Optional: normalize months like "jan" -> "01"
    if not month:
        return ""
    m = month.strip().lower()
    mapping = {
        "jan": "01","january":"01",
        "feb":"02","february":"02",
        "mar":"03","march":"03",
        "apr":"04","april":"04",
        "may":"05",
        "jun":"06","june":"06",
        "jul":"07","july":"07",
        "aug":"08","august":"08",
        "sep":"09","sept":"09","september":"09",
        "oct":"10","october":"10",
        "nov":"11","november":"11",
        "dec":"12","december":"12",
    }
    return mapping.get(m[:3], m)

def main():
    if len(sys.argv) < 2:
        print("Usage: bib2ascii.py input.bib [fields...]", file=sys.stderr)
        sys.exit(1)

    bibfile = sys.argv[1]
    fields = [f.lower() for f in sys.argv[2:]] if len(sys.argv) > 2 else ["author","title","year"]

    text = open(bibfile, "r", encoding="utf-8", errors="replace").read()
    entries = read_entries(text)

    for entry in entries:
        f = extract_fields(entry)
        parts = []
        for name in fields:
            val = f.get(name, "")
            if name == "month":
                val = month_from_text(val)
            parts.append(val)
        print("   ".join(parts))

if __name__ == "__main__":
    main()
