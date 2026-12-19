"""Separate qualitative code structure notes (never replaces automated test results)."""

import re
from typing import Any


def generate_qualitative_code_feedback(source_code: str, language: str) -> dict[str, Any]:
    """Provide lightweight static readability & edge-case notes without claiming full correctness."""
    lines = [ln for ln in source_code.splitlines() if ln.strip()]
    has_comments = any(ln.strip().startswith(("#", "//", "/*")) for ln in lines)
    has_functions = bool(re.search(r"\b(def |function |public |void |int |auto )\w+\s*\(", source_code))
    has_error_handling = bool(re.search(r"\b(try|catch|except|if\s+not|nullptr|None|null)\b", source_code))

    notes: list[str] = []
    if has_functions:
        notes.append("Solution is modularized into named function(s).")
    else:
        notes.append("Consider organizing logic into helper functions for readability.")
    if has_comments:
        notes.append("Includes inline comments explaining key steps.")
    if has_error_handling:
        notes.append("Includes conditional guards or exception handling for edge cases.")
    else:
        notes.append("Check empty input, boundary indices, or error handling where applicable.")

    return {
        "language": language,
        "non_empty_lines": len(lines),
        "has_functions": has_functions,
        "has_comments": has_comments,
        "has_edge_case_guards": has_error_handling,
        "notes": notes,
        "disclaimer": "Static readability notes only — automated test case outcomes determine correctness.",
    }
