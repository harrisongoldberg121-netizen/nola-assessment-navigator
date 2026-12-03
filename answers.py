"""Post-process chatbot answers so citations are always valid.

The model is told to cite [1]-[13] (CLAUDE.md 2.10), [P] (property record) and [N] (neighborhood data),
and to end with a FOLLOWUPS line. This module:
  - pulls out the follow-up questions,
  - removes any sources list the model wrote anyway,
  - drops citations that don't exist (e.g. "[2.8]" or "[14]"), and [P]/[N] when no property is loaded,
  - builds the Sources list from the citations actually used, in order.
"""

from __future__ import annotations

import re

CITE = re.compile(r"\[([^\[\]]{1,20})\]")


def clean_answer(text: str, sources: dict, has_property: bool, property_url: str = "") -> tuple[str, list, list]:
    followups: list[str] = []
    m = re.search(r"\n?\s*\**FOLLOWUPS:?\**\s*(.+)\s*$", text, re.I | re.S)
    if m:
        followups = [f.strip(" -*") for f in m.group(1).split("|") if f.strip(" -*")][:3]
        text = text[: m.start()]
    text = re.split(r"\n\s*\**\s*Sources?\s*:?\s*\**\s*(?:\n|$)", text, maxsplit=1, flags=re.I)[0].rstrip()

    valid = set(sources) | ({"P", "N"} if has_property else set())
    used: list[str] = []

    def fix(mm):
        labels = [x.strip() for x in re.split(r"[,;]", mm.group(1))]
        looks_like_cite = all(re.fullmatch(r"\d+(\.\d+)?|[PN]", x) for x in labels)
        if not looks_like_cite:
            return mm.group(0)  # ordinary bracketed text, leave it
        keep = [x for x in labels if x in valid]
        for x in keep:
            if x not in used:
                used.append(x)
        return "".join(f"[{x}]" for x in keep)

    text = CITE.sub(fix, text)
    text = re.sub(r"[ \t]+([.,;:])", r"\1", text)

    out = []
    for k in used:
        if k == "P":
            out.append(("P", "Property record: 2026 Orleans Parish assessment roll (course data) and official tax bill",
                        property_url or "https://www.nolaassessor.com/"))
        elif k == "N":
            out.append(("N", "Neighborhood comparison: 2026 roll, nearby recorded sales, course sales-ratio analysis", ""))
        else:
            out.append((k, *sources[k]))
    return text, out, followups
