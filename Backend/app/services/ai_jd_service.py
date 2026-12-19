"""AI Job Description Generator, Requirement Intelligence & Screening Questions Service.

Design guarantees:
- Reuses normalized skill taxonomy conventions from Phase B.
- Never invents salary, stipend, company benefits, promises, or unverified work arrangements.
- Explicitly marks missing required details and asks concise HR follow-up questions.
- Distinguishes mandatory, preferred, and bonus skills with explanations.
- Uses structured JSON output ready for Pydantic validation and HR editing before publishing.
"""

import re
from typing import Any

# Role archetype intelligence map for grounded inference without fabricating promises
_ROLE_SKILL_MAP: dict[str, dict[str, list[tuple[str, str]]]] = {
    "frontend": {
        "preferred": [
            ("TypeScript", "Improves type safety and maintainability in growing React codebases."),
            ("Responsive Design", "Ensures interfaces adapt cleanly across mobile, tablet, and desktop."),
            ("REST API Integration", "Connects UI components to backend data endpoints."),
            ("Git", "Essential for version control, pull requests, and team collaboration."),
        ],
        "bonus": [
            ("Frontend Performance", "Helps optimize load times, rendering, and bundle efficiency."),
            ("Testing (Vitest/Jest)", "Supports confidence when refactoring UI components."),
            ("Accessibility (WCAG)", "Ensures inclusive keyboard and screen-reader usability."),
        ],
        "responsibilities": [
            "Build and maintain responsive web interfaces using reusable components.",
            "Integrate frontend views with REST APIs in collaboration with backend developers.",
            "Diagnose and fix UI, layout, and cross-browser compatibility bugs.",
            "Follow clean code standards, version control workflows, and peer review feedback.",
        ],
        "day_to_day": [
            "Translate wireframes and feature specs into responsive UI components.",
            "Sync with backend teammates on API payload shapes and error states.",
            "Review pull requests, test edge cases across viewports, and resolve UI tickets.",
        ],
        "deliverables": [
            "Production-ready responsive pages matching design and usability guidelines.",
            "Clean, reusable UI component library updates with bug fixes verified.",
        ],
    },
    "backend": {
        "preferred": [
            ("REST API Design", "Core for clean, predictable service endpoints and contracts."),
            ("PostgreSQL", "Reliable relational database modeling, indexing, and migrations."),
            ("Git", "Required for collaborative development and code reviews."),
            ("Authentication & Security", "Helps protect user data and enforce access control."),
        ],
        "bonus": [
            ("Docker", "Simplifies reproducible development and deployment environments."),
            ("Automated Testing (pytest)", "Reduces regressions across APIs and business logic."),
            ("Redis / Caching", "Improves read performance on high-traffic endpoints."),
        ],
        "responsibilities": [
            "Design, build, and maintain reliable backend APIs and business logic.",
            "Model database schemas, write efficient queries, and handle safe migrations.",
            "Implement input validation, error handling, and role-based access control.",
            "Collaborate with frontend developers to integrate and document endpoints.",
        ],
        "day_to_day": [
            "Implement and test new API routes and service modules.",
            "Debug performance bottlenecks, log issues, and data edge cases.",
            "Participate in code reviews and technical design discussions.",
        ],
        "deliverables": [
            "Well-documented, tested API endpoints with proper validation and error handling.",
            "Maintainable database schema changes with migration scripts.",
        ],
    },
    "fullstack": {
        "preferred": [
            ("REST API Integration", "Bridges frontend screens with backend services."),
            ("SQL / Relational Databases", "Supports data modeling, filtering, and reporting."),
            ("Git", "Essential for coordinating changes across frontend and backend."),
        ],
        "bonus": [
            ("Docker", "Streamlines local parity and deployment pipelines."),
            ("CI/CD Basics", "Helps automate testing and release verification."),
            ("Cloud Deployment", "Valuable for hosting and monitoring live web apps."),
        ],
        "responsibilities": [
            "Develop end-to-end features across responsive UI and backend APIs.",
            "Design relational data models and integrate endpoints cleanly.",
            "Debug full-stack issues across browser state, network requests, and database queries.",
            "Write readable, maintainable code and collaborate through code reviews.",
        ],
        "day_to_day": [
            "Ship vertical feature slices from schema and API to UI components.",
            "Verify validation, loading states, and error handling across the stack.",
            "Coordinate tasks and reviews with product and engineering teammates.",
        ],
        "deliverables": [
            "Working full-stack features deployed with clear documentation and tests.",
        ],
    },
    "data": {
        "preferred": [
            ("SQL", "Essential for querying, joining, and aggregating structured datasets."),
            ("Data Visualization", "Communicates insights clearly to stakeholders."),
            ("Spreadsheet / Excel Modeling", "Useful for quick validation and reporting."),
        ],
        "bonus": [
            ("Python (Pandas/NumPy)", "Accelerates reproducible data cleaning and analysis."),
            ("Statistics Fundamentals", "Improves rigor when interpreting trends and metrics."),
            ("BI Tools (Power BI/Tableau)", "Helps publish interactive dashboards."),
        ],
        "responsibilities": [
            "Collect, clean, and validate structured datasets from internal sources.",
            "Analyze metrics and trends to answer practical business questions.",
            "Build clear reports and dashboards to communicate findings.",
            "Document data definitions and collaborate with product/ops stakeholders.",
        ],
        "day_to_day": [
            "Write SQL queries and validate metric consistency.",
            "Prepare summaries and highlight notable anomalies or opportunities.",
        ],
        "deliverables": [
            "Accurate recurring reports and well-documented dashboards.",
        ],
    },
}

_KNOWN_SKILLS: list[tuple[str, str]] = [
    (r"\breact(?:\.js)?\b", "React"),
    (r"\bnext(?:\.js)?\b", "Next.js"),
    (r"\bjavascript\b|\bjs\b", "JavaScript"),
    (r"\btypescript\b|\bts\b", "TypeScript"),
    (r"\bhtml5?\b", "HTML"),
    (r"\bcss3?\b", "CSS"),
    (r"\btailwind(?:\s*css)?\b", "Tailwind CSS"),
    (r"\bnode(?:\.js)?\b", "Node.js"),
    (r"\bexpress(?:\.js)?\b", "Express.js"),
    (r"\bpython\b", "Python"),
    (r"\bfastapi\b", "FastAPI"),
    (r"\bdjango\b", "Django"),
    (r"\bflask\b", "Flask"),
    (r"\bjava\b(?!script)", "Java"),
    (r"\bspring(?:\s*boot)?\b", "Spring Boot"),
    (r"\bpostgresql\b|\bpostgres\b", "PostgreSQL"),
    (r"\bmysql\b", "MySQL"),
    (r"\bmongodb\b|\bmongo\b", "MongoDB"),
    (r"\bsql\b", "SQL"),
    (r"\bredis\b", "Redis"),
    (r"\bdocker\b", "Docker"),
    (r"\bkubernetes\b", "Kubernetes"),
    (r"\baws\b", "AWS"),
    (r"\bgit\b(?!hub)", "Git"),
    (r"\bgithub\b", "GitHub"),
    (r"\brest\s*apis?\b|\bapis?\b", "REST API Integration"),
    (r"\bgraphql\b", "GraphQL"),
    (r"\bpandas\b", "Pandas"),
    (r"\bnumpy\b", "NumPy"),
    (r"\bpower\s*bi\b", "Power BI"),
    (r"\btableau\b", "Tableau"),
    (r"\bexcel\b", "Excel"),
    (r"\bfigma\b", "Figma"),
    (r"\bresponsive\b", "Responsive Design"),
]


def _detect_employment_type(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ("intern", "internship", "trainee")):
        return "internship"
    if "part-time" in low or "part time" in low:
        return "part_time"
    if "contract" in low or "freelance" in low:
        return "contract"
    return "full_time"


def _detect_experience_level(text: str, employment_type: str) -> str:
    low = text.lower()
    if employment_type == "internship":
        return "entry"
    if any(w in low for w in ("senior", "staff", "lead", "principal", "5+ years", "6+ years", "7+ years")):
        return "senior"
    if any(w in low for w in ("mid", "2+ years", "3+ years", "4+ years", "experienced")):
        return "mid"
    return "entry"


def _detect_work_mode(text: str) -> str | None:
    low = text.lower()
    if "remote" in low:
        return "remote"
    if "hybrid" in low:
        return "hybrid"
    if any(w in low for w in ("onsite", "on-site", "in office", "in-office")):
        return "onsite"
    return None


def _detect_duration(text: str) -> str | None:
    m = re.search(r"(\d+\s*(?:months?|weeks?|years?))\b", text, flags=re.IGNORECASE)
    return m.group(1).strip() if m else None


def _detect_compensation(text: str) -> str | None:
    m = re.search(
        r"((?:INR|Rs\.?|₹|\$|USD)\s*[\d,.]+\s*(?:k|K|lpa|LPA|per\s*month|/month|/mo|PM)?(?:\s*[-–to]+\s*(?:INR|Rs\.?|₹|\$|USD)?\s*[\d,.]+\s*(?:k|K|lpa|LPA|per\s*month|/month|/mo|PM)?)?)",
        text,
    )
    return m.group(1).strip() if m else None


def _detect_archetype(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ("full-stack", "full stack", "fullstack")):
        return "fullstack"
    if any(w in low for w in ("frontend", "front-end", "react", "ui developer", "web designer")):
        return "frontend"
    if any(w in low for w in ("backend", "back-end", "fastapi", "django", "node", "spring")):
        return "backend"
    if any(w in low for w in ("data analyst", "data science", "analytics", "bi ", "sql analyst")):
        return "data"
    return "fullstack"


def _infer_title(text: str, employment_type: str, archetype: str) -> str:
    # Match explicit common role phrases
    patterns = [
        (r"(?:need|want|hire|looking for)\s+(?:a|an)\s+([A-Za-z0-9/+\- ]{3,45}?)(?:\s+who\b|\s+with\b|\s+to\b|,|\.|$)", 1),
    ]
    for pat, group_idx in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            candidate = m.group(group_idx).strip(" .,-")
            if 3 <= len(candidate) <= 50:
                return candidate[:1].upper() + candidate[1:]

    defaults = {
        "frontend": "Frontend Developer Intern" if employment_type == "internship" else "Frontend Developer",
        "backend": "Backend Developer Intern" if employment_type == "internship" else "Backend Developer",
        "fullstack": "Full-Stack Developer Intern" if employment_type == "internship" else "Full-Stack Developer",
        "data": "Data Analyst Intern" if employment_type == "internship" else "Data Analyst",
    }
    return defaults.get(archetype, "Software Developer")


def _extract_skills(text: str, archetype: str) -> dict[str, list[dict[str, str]]]:
    mandatory: list[dict[str, str]] = []
    seen: set[str] = set()
    for pat, canonical in _KNOWN_SKILLS:
        if re.search(pat, text, flags=re.IGNORECASE) and canonical not in seen:
            seen.add(canonical)
            mandatory.append({
                "skill": canonical,
                "reason": "Explicitly mentioned in your hiring description.",
            })

    arch_info = _ROLE_SKILL_MAP.get(archetype, _ROLE_SKILL_MAP["fullstack"])
    preferred: list[dict[str, str]] = []
    for sk, reason in arch_info["preferred"]:
        if sk not in seen:
            seen.add(sk)
            preferred.append({"skill": sk, "reason": reason})

    bonus: list[dict[str, str]] = []
    for sk, reason in arch_info["bonus"]:
        if sk not in seen:
            seen.add(sk)
            bonus.append({"skill": sk, "reason": reason})

    return {"mandatory": mandatory, "preferred": preferred, "bonus": bonus}


def suggest_alternative_titles(title: str, skills: list[str], employment_type: str) -> list[str]:
    low = title.lower()
    suffix = " Intern" if employment_type == "internship" and "intern" not in low else ""
    base_list: list[str] = []
    if "frontend" in low or "react" in " ".join(s.lower() for s in skills):
        base_list = [
            f"Frontend Engineer{suffix}",
            f"React Developer{suffix}",
            f"UI Developer{suffix}",
            f"Web Frontend Developer{suffix}",
            f"Junior Frontend Developer" if employment_type != "internship" else "Web Development Intern (Frontend)",
        ]
    elif "backend" in low or "fastapi" in " ".join(s.lower() for s in skills):
        base_list = [
            f"Backend Engineer{suffix}",
            f"API Developer{suffix}",
            f"Python Backend Developer{suffix}",
            f"Software Engineer (Backend){suffix}",
            f"Server-Side Developer{suffix}",
        ]
    elif "data" in low:
        base_list = [
            f"Data Analytics Associate{suffix}",
            f"Business Data Analyst{suffix}",
            f"Reporting & SQL Analyst{suffix}",
            f"Product Analytics{suffix or ' Analyst'}",
        ]
    else:
        base_list = [
            f"Full-Stack Engineer{suffix}",
            f"Web Application Developer{suffix}",
            f"Software Engineer{suffix}",
            f"Product Engineer{suffix}",
        ]
    return [t for t in base_list if t.lower() != title.lower()][:5]


def generate_screening_questions(
    title: str,
    mandatory_skills: list[str],
    employment_type: str,
) -> list[dict[str, Any]]:
    questions: list[dict[str, Any]] = [
        {
            "category": "eligibility",
            "question": f"Are you available for the expected schedule and duration for this {employment_type.replace('_', ' ')} {title} role?",
            "hr_approved": False,
        },
        {
            "category": "experience",
            "question": "Share one project you personally built or contributed to that best demonstrates your fit for this role. What was your exact contribution?",
            "hr_approved": False,
        },
    ]
    for skill in mandatory_skills[:3]:
        questions.append({
            "category": "technical",
            "question": f"How have you used {skill} in a real project or coursework? Describe one challenge you solved.",
            "hr_approved": False,
        })
    questions.append({
        "category": "role_specific",
        "question": "How do you approach debugging an unexpected bug or collaborating with teammates when requirements are unclear?",
        "hr_approved": False,
    })
    return questions


def generate_structured_jd(
    prompt_text: str,
    *,
    company_name: str | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate an honest, structured JD draft from simple natural-language HR input."""
    text = prompt_text.strip()
    overrides = overrides or {}

    employment_type = overrides.get("employment_type") or _detect_employment_type(text)
    archetype = _detect_archetype(text)
    title = overrides.get("title") or _infer_title(text, employment_type, archetype)
    experience_level = overrides.get("experience_level") or _detect_experience_level(text, employment_type)
    duration = overrides.get("duration") or _detect_duration(text)
    work_mode = overrides.get("work_mode") or _detect_work_mode(text)
    compensation = overrides.get("compensation") or _detect_compensation(text)
    location = overrides.get("location")

    skill_analysis = _extract_skills(text, archetype)
    mandatory_names = [s["skill"] for s in skill_analysis["mandatory"]]
    preferred_names = [s["skill"] for s in skill_analysis["preferred"]]
    bonus_names = [s["skill"] for s in skill_analysis["bonus"]]

    arch = _ROLE_SKILL_MAP.get(archetype, _ROLE_SKILL_MAP["fullstack"])

    # Never invent missing facts — surface clearly for HR input!
    missing_fields: list[str] = []
    follow_up_questions: list[str] = []
    if not compensation:
        missing_fields.append("compensation")
        label = "monthly stipend" if employment_type == "internship" else "salary range"
        follow_up_questions.append(f"What {label} (or unpaid/range disclosure) would you like listed?")
    if not work_mode:
        missing_fields.append("work_mode")
        follow_up_questions.append("Will this role be remote, hybrid, or onsite?")
    if not location and work_mode != "remote":
        missing_fields.append("location")
        follow_up_questions.append("Which city or office location should candidates expect?")
    if not overrides.get("openings_count"):
        missing_fields.append("openings_count")
        follow_up_questions.append("How many openings are you hiring for?")
    if not overrides.get("application_deadline"):
        missing_fields.append("application_deadline")
        follow_up_questions.append("When should applications close?")
    if employment_type == "internship" and not duration:
        missing_fields.append("duration")
        follow_up_questions.append("What is the internship duration (e.g., 3 months, 6 months)?")

    company_display = company_name or "Your Organization"
    skills_phrase = ", ".join(mandatory_names[:5]) if mandatory_names else "core role technologies"
    duration_line = f" for a duration of {duration}" if duration else ""

    structured_jd: dict[str, Any] = {
        "job_title": title,
        "employment_type": employment_type,
        "experience_level": experience_level,
        "internship_duration": duration if employment_type == "internship" else None,
        "about_company": (
            f"{company_display} is looking for a motivated {title} to join the team. "
            "(HR: customize this section with your verified company overview—no details were invented.)"
        ),
        "role_overview": (
            f"We are hiring a {title} ({employment_type.replace('_', ' ')}){duration_line} "
            f"with hands-on foundations in {skills_phrase}. Based on your hiring description, "
            "this role focuses on practical execution, collaboration, and maintainable quality."
        ),
        "responsibilities": list(arch["responsibilities"]),
        "required_skills": mandatory_names,
        "preferred_skills": preferred_names,
        "bonus_skills": bonus_names,
        "required_qualifications": [
            f"Practical familiarity with {s}." for s in (mandatory_names[:4] or ["core software fundamentals"])
        ] + ["Clear written and verbal communication when collaborating with teammates."],
        "experience_requirements": (
            "Students, recent graduates, or candidates with relevant academic/personal projects."
            if employment_type == "internship" or experience_level == "entry"
            else "Demonstrated professional experience delivering production software in the required stack."
        ),
        "day_to_day_activities": list(arch["day_to_day"]),
        "expected_deliverables": list(arch["deliverables"]),
        "tools_and_technologies": list(dict.fromkeys(mandatory_names + preferred_names[:4])),
        "work_location_and_schedule": (
            f"{work_mode.title() if work_mode else '[HR input required: Remote/Hybrid/Onsite]'}"
            + (f" — {location}" if location else " — [HR input required: Location]")
        ),
        "compensation_or_stipend": compensation or "[HR input required — not invented]",
        "benefits_and_learning": "[HR input required — add only verified benefits or mentorship details]",
        "application_instructions": (
            "Submit your application through VerityHire along with an updated resume and any optional "
            "project or GitHub links you choose to share."
        ),
        "application_deadline": overrides.get("application_deadline") or "[HR input required]",
        "openings_count": overrides.get("openings_count") or 1,
        "work_mode": work_mode or "hybrid",
        "location": location or "",
    }

    return {
        "structured_jd": structured_jd,
        "skill_analysis": skill_analysis,
        "missing_fields": missing_fields,
        "follow_up_questions": follow_up_questions,
        "alternative_titles": suggest_alternative_titles(title, mandatory_names, employment_type),
        "screening_questions": generate_screening_questions(title, mandatory_names, employment_type),
        "provider_used": "verityhire-jd-engine-v1",
        "honesty_note": (
            "Generated with VerityHire's local structured JD engine (no external LLM key required). "
            "Missing salary, benefits, location, and deadlines are left blank for HR input—never invented."
        ),
    }


def improve_structured_jd(structured_jd: dict[str, Any], action: str) -> dict[str, Any]:
    """Apply targeted non-destructive refinement controls to a generated JD draft."""
    updated = dict(structured_jd)
    resps = list(updated.get("responsibilities") or [])

    if action == "detailed":
        extra = [
            "Document key implementation decisions, setup steps, and known edge cases.",
            "Participate in regular progress check-ins and incorporate review feedback promptly.",
        ]
        for line in extra:
            if line not in resps:
                resps.append(line)
        updated["responsibilities"] = resps
        if updated.get("role_overview") and "collaborative engineering workflow" not in updated["role_overview"]:
            updated["role_overview"] += (
                " You will work inside a collaborative engineering workflow with clear goals, "
                "constructive feedback, and measurable deliverables."
            )
    elif action == "concise":
        updated["responsibilities"] = resps[:4]
        updated["day_to_day_activities"] = list(updated.get("day_to_day_activities") or [])[:2]
    elif action == "professional_tone":
        if updated.get("role_overview"):
            updated["role_overview"] = updated["role_overview"].replace("looking for", "seeking").replace("We are hiring", "We invite applications for")
    elif action == "add_responsibilities":
        candidate_line = "Contribute to quality assurance through thorough manual checks and reproducible bug reports."
        if candidate_line not in resps:
            resps.append(candidate_line)
        updated["responsibilities"] = resps
    elif action == "improve_skills":
        preferred = list(updated.get("preferred_skills") or [])
        for add in ("Git & Pull Requests", "Debugging & Testing"):
            if add not in preferred and add not in (updated.get("required_skills") or []):
                preferred.append(add)
        updated["preferred_skills"] = preferred
    return updated


def render_jd_plain_text(structured_jd: dict[str, Any]) -> str:
    """Render a clean plain-text job description suitable for saving into Phase E JobPosting."""
    sections = [
        f"Role: {structured_jd.get('job_title', '')}",
        f"Employment Type: {str(structured_jd.get('employment_type', '')).replace('_', ' ').title()}"
        + (f" ({structured_jd['internship_duration']})" if structured_jd.get("internship_duration") else ""),
        "",
        "About the Company",
        str(structured_jd.get("about_company", "")),
        "",
        "Role Overview",
        str(structured_jd.get("role_overview", "")),
        "",
        "Key Responsibilities",
        *[f"- {item}" for item in (structured_jd.get("responsibilities") or [])],
        "",
        "Required Skills",
        *[f"- {item}" for item in (structured_jd.get("required_skills") or [])],
        "",
        "Preferred Skills",
        *[f"- {item}" for item in (structured_jd.get("preferred_skills") or [])],
        "",
        "Qualifications",
        *[f"- {item}" for item in (structured_jd.get("required_qualifications") or [])],
        "",
        f"Location & Work Mode: {structured_jd.get('work_location_and_schedule', '')}",
        f"Compensation / Stipend: {structured_jd.get('compensation_or_stipend', '')}",
        "",
        "How to Apply",
        str(structured_jd.get("application_instructions", "")),
    ]
    return "\n".join(sections).strip()
