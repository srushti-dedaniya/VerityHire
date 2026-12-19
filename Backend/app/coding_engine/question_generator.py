"""Curated skill-aligned coding question suggestion engine (HR reviews before publish)."""

from typing import Any

QUESTION_BANK: list[dict[str, Any]] = [
    {
        "title": "Two Sum Indices",
        "category": "Hashing",
        "skills": ["python", "javascript", "java", "cpp", "data structures"],
        "difficulty": "easy",
        "description": "Given an integer array and a target integer, print the zero-based indices of the two distinct elements that sum to the target.",
        "input_format": "Line 1: space-separated integers. Line 2: integer target.",
        "output_format": "Two space-separated indices (smaller first).",
        "constraints": "2 <= n <= 10^5; exactly one valid pair exists.",
        "sample_input": "2 7 11 15\n9",
        "sample_output": "0 1",
        "explanation": "nums[0] + nums[1] = 2 + 7 = 9.",
        "expected_time_complexity": "O(n)",
        "expected_space_complexity": "O(n)",
        "marks": 25.0,
        "test_cases": [
            {"input": "2 7 11 15\n9", "expected_output": "0 1", "is_hidden": False},
            {"input": "3 2 4\n6", "expected_output": "1 2", "is_hidden": True},
            {"input": "3 3\n6", "expected_output": "0 1", "is_hidden": True},
        ],
    },
    {
        "title": "Valid Balanced Parentheses",
        "category": "Stacks",
        "skills": ["python", "javascript", "java", "cpp", "algorithms"],
        "difficulty": "easy",
        "description": "Determine whether a string containing '(', ')', '{', '}', '[', ']' is properly balanced and nested.",
        "input_format": "A single line string s.",
        "output_format": "Print true if balanced, otherwise false.",
        "constraints": "1 <= len(s) <= 10^4",
        "sample_input": "({[]})",
        "sample_output": "true",
        "explanation": "Each closing bracket matches the most recently opened unmatched bracket.",
        "expected_time_complexity": "O(n)",
        "expected_space_complexity": "O(n)",
        "marks": 25.0,
        "test_cases": [
            {"input": "({[]})", "expected_output": "true", "is_hidden": False},
            {"input": "([)]", "expected_output": "false", "is_hidden": True},
            {"input": "(((", "expected_output": "false", "is_hidden": True},
        ],
    },
    {
        "title": "First Non-Repeating Character",
        "category": "Strings",
        "skills": ["python", "javascript", "java", "cpp", "backend", "frontend"],
        "difficulty": "medium",
        "description": "Return the zero-based index of the first character in a string that appears exactly once, or -1 if none exists.",
        "input_format": "A single lowercase string s.",
        "output_format": "An integer index or -1.",
        "constraints": "1 <= len(s) <= 10^5",
        "sample_input": "verityhire",
        "sample_output": "0",
        "explanation": "'v' occurs once and appears at index 0.",
        "expected_time_complexity": "O(n)",
        "expected_space_complexity": "O(1)",
        "marks": 30.0,
        "test_cases": [
            {"input": "verityhire", "expected_output": "0", "is_hidden": False},
            {"input": "aabb", "expected_output": "-1", "is_hidden": True},
            {"input": "leetcode", "expected_output": "0", "is_hidden": True},
        ],
    },
    {
        "title": "Maximum Subarray Sum",
        "category": "Dynamic Programming",
        "skills": ["python", "java", "cpp", "algorithms", "problem solving"],
        "difficulty": "medium",
        "description": "Find the contiguous non-empty subarray with the largest possible sum using Kadane's algorithm or equivalent.",
        "input_format": "One line of space-separated integers.",
        "output_format": "A single integer representing the maximum subarray sum.",
        "constraints": "1 <= n <= 10^5; -10^4 <= a[i] <= 10^4",
        "sample_input": "-2 1 -3 4 -1 2 1 -5 4",
        "sample_output": "6",
        "explanation": "Subarray [4, -1, 2, 1] has sum 6.",
        "expected_time_complexity": "O(n)",
        "expected_space_complexity": "O(1)",
        "marks": 40.0,
        "test_cases": [
            {"input": "-2 1 -3 4 -1 2 1 -5 4", "expected_output": "6", "is_hidden": False},
            {"input": "-5 -2 -9", "expected_output": "-2", "is_hidden": True},
            {"input": "1 2 3 4", "expected_output": "10", "is_hidden": True},
        ],
    },
    {
        "title": "Department Top Earners Query",
        "category": "SQL",
        "skills": ["sql", "postgresql", "database", "backend"],
        "difficulty": "medium",
        "description": "Given tables employees(id, name, department, salary), design a SQL query returning each department's highest salary and matching employee names.",
        "input_format": "SQL query specification.",
        "output_format": "Rows: department, name, salary.",
        "constraints": "Handle ties properly using DENSE_RANK or subquery.",
        "sample_input": "(SQL Schema: employees(id, name, department, salary))",
        "sample_output": "SELECT department, name, salary FROM ...",
        "explanation": "Window functions avoid dropping tied top earners.",
        "expected_time_complexity": "O(n log n)",
        "expected_space_complexity": "O(n)",
        "marks": 30.0,
        "test_cases": [],
    },
]


def recommend_questions(
    *,
    required_skills: list[str],
    difficulty: str = "medium",
    count: int = 3,
) -> list[dict[str, Any]]:
    """Recommend curated draft questions matching requested skills & difficulty."""
    skill_tokens = {s.strip().lower() for s in required_skills if s.strip()}
    diff = difficulty.strip().lower()

    scored: list[tuple[int, dict[str, Any]]] = []
    for q in QUESTION_BANK:
        overlap = sum(1 for s in q["skills"] if s in skill_tokens)
        diff_bonus = 2 if q["difficulty"] == diff else 0
        scored.append((overlap * 3 + diff_bonus, q))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [dict(q, is_ai_suggested=True, hr_reviewed=False) for _, q in scored[: max(1, min(count, len(QUESTION_BANK)))]]
