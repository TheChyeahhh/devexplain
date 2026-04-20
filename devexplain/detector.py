from __future__ import annotations

import re

_CRON_FIELD = r"(\*(/\d+)?|\d+(-\d+)?(,\d+(-\d+)?)*)"
CRON_PATTERN = re.compile(
    r"^(@(annually|yearly|monthly|weekly|daily|hourly|reboot)$)"
    r"|^(" + (_CRON_FIELD + r"\s+") * 4 + _CRON_FIELD + r")\s*$"
)

SQL_KEYWORDS = re.compile(
    r"^\s*(SELECT|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|WITH|EXPLAIN|TRUNCATE|MERGE)\b",
    re.IGNORECASE,
)

REGEX_PATTERN = re.compile(r"^/.+/[gimsuy]*$")

ENV_LINE = re.compile(r"^[A-Z0-9_]+=.+$", re.MULTILINE)


def detect_type(value: str) -> str:
    v = value.strip()

    if CRON_PATTERN.match(v):
        return "cron"
    if SQL_KEYWORDS.match(v):
        return "sql"
    if REGEX_PATTERN.match(v):
        return "regex"
    # .env: one or more KEY=VALUE lines
    if ENV_LINE.search(v) and "=" in v and not v.startswith("{"):
        return "env"
    # JSON
    if (v.startswith("{") and v.endswith("}")) or (v.startswith("[") and v.endswith("]")):
        return "json"
    # YAML: indented key: value pairs
    if re.search(r"^\s*\w[\w\s]*:\s*\S", v, re.MULTILINE) and not SQL_KEYWORDS.match(v):
        return "yaml"
    return "code"


TYPE_LABELS = {
    "regex": "Regular Expression",
    "sql": "SQL Query",
    "env": ".env / Environment Variable",
    "cron": "Cron Expression",
    "json": "JSON",
    "yaml": "YAML",
    "code": "Code Snippet",
}


def build_prompt(value: str, detected_type: str) -> str:
    label = TYPE_LABELS.get(detected_type, "Code")

    type_instructions = {
        "regex": (
            "Break down every component of this regex: character classes, quantifiers, anchors, "
            "groups, lookaheads/lookbehinds, and flags. Give 2-3 example strings it would match "
            "and 1-2 it would NOT match."
        ),
        "sql": (
            "Explain what this query does in plain English. Break down each clause "
            "(SELECT, FROM, WHERE, JOIN, GROUP BY, etc.), explain any functions used, "
            "and note any performance considerations or potential issues."
        ),
        "env": (
            "Explain what each environment variable does, what service or framework typically "
            "uses it, what the value means (if parseable), and flag any security concerns "
            "(e.g. secrets in plaintext, weak values)."
        ),
        "cron": (
            "Explain exactly when this cron job runs in plain English. Break down each field "
            "(minute, hour, day of month, month, day of week). Give the next 3 example run times. "
            "Note any edge cases (e.g. 'last day of month' quirks)."
        ),
        "json": (
            "Explain the structure of this JSON. Describe what each key likely represents, "
            "the data types used, and the overall purpose of this object/array."
        ),
        "yaml": (
            "Explain this YAML structure. Describe what each key does, the data types, "
            "nesting relationships, and what system or framework this config likely belongs to."
        ),
        "code": (
            "Explain what this code does step by step. Identify the language if possible, "
            "describe the logic, and flag any potential bugs or improvements."
        ),
    }

    instruction = type_instructions.get(detected_type, type_instructions["code"])

    return f"""You are a developer tool that explains technical syntax clearly and concisely.

The user has provided a {label}. {instruction}

Respond in this exact format:

## What it is
One sentence describing what type of thing this is.

## Plain English Explanation
Clear explanation a junior developer could understand. No jargon without definition.

## Breakdown
Go piece by piece through the input and explain each part.

## Example / Use Case
Show a realistic example of where this would be used.

## Watch Out For
Any gotchas, edge cases, security concerns, or common mistakes with this pattern.

---
Input:
{value}"""
