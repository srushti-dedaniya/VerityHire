"""Curated, normalized skill taxonomy with strict alias matching and no false merges."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SkillEntry:
    canonical: str
    category: str
    aliases: tuple[str, ...]
    case_sensitive: bool = False


SKILL_TAXONOMY: tuple[SkillEntry, ...] = (
    # Programming Languages
    SkillEntry("Python", "programming_languages", ("python", "python3", "py")),
    SkillEntry("JavaScript", "programming_languages", ("javascript", "js", "es6", "ecmascript")),
    SkillEntry("TypeScript", "programming_languages", ("typescript", "ts")),
    SkillEntry("Java", "programming_languages", ("java", "core java")),
    SkillEntry("C++", "programming_languages", ("c++", "cpp")),
    SkillEntry("C#", "programming_languages", ("c#", "csharp", "c-sharp")),
    SkillEntry("C", "programming_languages", ("C",), case_sensitive=True),
    SkillEntry("Go", "programming_languages", ("golang", "Go"), case_sensitive=True),
    SkillEntry("Rust", "programming_languages", ("rust", "rustlang")),
    SkillEntry("Kotlin", "programming_languages", ("kotlin",)),
    SkillEntry("Swift", "programming_languages", ("swift",)),
    SkillEntry("PHP", "programming_languages", ("php",)),
    SkillEntry("Ruby", "programming_languages", ("ruby",)),
    SkillEntry("SQL", "programming_languages", ("sql", "structured query language")),
    SkillEntry("HTML", "programming_languages", ("html", "html5")),
    SkillEntry("CSS", "programming_languages", ("css", "css3")),
    SkillEntry("R", "programming_languages", ("R",), case_sensitive=True),
    SkillEntry("Bash", "programming_languages", ("bash", "shell scripting", "shell")),

    # Frameworks
    SkillEntry("React", "frameworks", ("react", "react.js", "reactjs")),
    SkillEntry("Next.js", "frameworks", ("next.js", "nextjs")),
    SkillEntry("Vue.js", "frameworks", ("vue", "vue.js", "vuejs")),
    SkillEntry("Angular", "frameworks", ("angular", "angularjs")),
    SkillEntry("Node.js", "frameworks", ("node.js", "nodejs", "node")),
    SkillEntry("Express.js", "frameworks", ("express.js", "expressjs", "express")),
    SkillEntry("FastAPI", "frameworks", ("fastapi", "fast api")),
    SkillEntry("Django", "frameworks", ("django", "django rest framework", "drf")),
    SkillEntry("Flask", "frameworks", ("flask",)),
    SkillEntry("Spring Boot", "frameworks", ("spring boot", "springboot", "spring framework")),
    SkillEntry("ASP.NET", "frameworks", ("asp.net", "asp.net core", "dotnet", ".net core", ".net")),
    SkillEntry("Tailwind CSS", "frameworks", ("tailwind", "tailwind css", "tailwindcss")),
    SkillEntry("Bootstrap", "frameworks", ("bootstrap",)),
    SkillEntry("GraphQL", "frameworks", ("graphql",)),
    SkillEntry("REST API", "frameworks", ("rest api", "rest apis", "restful", "restful apis", "rest")),

    # Libraries & ML
    SkillEntry("PyTorch", "libraries", ("pytorch",)),
    SkillEntry("TensorFlow", "libraries", ("tensorflow", "tf")),
    SkillEntry("Keras", "libraries", ("keras",)),
    SkillEntry("scikit-learn", "libraries", ("scikit-learn", "sklearn", "scikit learn")),
    SkillEntry("Pandas", "libraries", ("pandas",)),
    SkillEntry("NumPy", "libraries", ("numpy",)),
    SkillEntry("SQLAlchemy", "libraries", ("sqlalchemy",)),
    SkillEntry("Redux", "libraries", ("redux", "redux toolkit")),
    SkillEntry("Axios", "libraries", ("axios",)),
    SkillEntry("Pydantic", "libraries", ("pydantic",)),
    SkillEntry("LangChain", "libraries", ("langchain",)),
    SkillEntry("OpenCV", "libraries", ("opencv",)),
    SkillEntry("NLP", "libraries", ("nlp", "natural language processing")),
    SkillEntry("Machine Learning", "libraries", ("machine learning", "ml")),
    SkillEntry("Deep Learning", "libraries", ("deep learning",)),
    SkillEntry("Data Analysis", "libraries", ("data analysis", "data analytics")),
    SkillEntry("spaCy", "libraries", ("spacy",)),
    SkillEntry("Hugging Face", "libraries", ("hugging face", "huggingface", "transformers")),

    # Databases
    SkillEntry("PostgreSQL", "databases", ("postgresql", "postgres", "psql")),
    SkillEntry("MySQL", "databases", ("mysql",)),
    SkillEntry("SQLite", "databases", ("sqlite", "sqlite3")),
    SkillEntry("MongoDB", "databases", ("mongodb", "mongo")),
    SkillEntry("Redis", "databases", ("redis",)),
    SkillEntry("Oracle DB", "databases", ("oracle db", "oracle database", "pl/sql")),
    SkillEntry("Elasticsearch", "databases", ("elasticsearch", "elastic search")),
    SkillEntry("Firebase", "databases", ("firebase", "firestore")),
    SkillEntry("Supabase", "databases", ("supabase",)),

    # Cloud Platforms
    SkillEntry("AWS", "cloud_platforms", ("aws", "amazon web services")),
    SkillEntry("Google Cloud", "cloud_platforms", ("gcp", "google cloud", "google cloud platform")),
    SkillEntry("Azure", "cloud_platforms", ("azure", "microsoft azure")),
    SkillEntry("Vercel", "cloud_platforms", ("vercel",)),
    SkillEntry("Netlify", "cloud_platforms", ("netlify",)),
    SkillEntry("Heroku", "cloud_platforms", ("heroku",)),

    # Developer Tools & DevOps
    SkillEntry("Git", "developer_tools", ("git",)),
    SkillEntry("GitHub", "developer_tools", ("github",)),
    SkillEntry("GitLab", "developer_tools", ("gitlab",)),
    SkillEntry("Docker", "developer_tools", ("docker", "containerization")),
    SkillEntry("Kubernetes", "developer_tools", ("kubernetes", "k8s")),
    SkillEntry("CI/CD", "developer_tools", ("ci/cd", "cicd", "github actions", "jenkins")),
    SkillEntry("Linux", "developer_tools", ("linux", "ubuntu")),
    SkillEntry("Postman", "developer_tools", ("postman",)),
    SkillEntry("Jira", "developer_tools", ("jira",)),
    SkillEntry("Figma", "developer_tools", ("figma",)),
    SkillEntry("Vite", "developer_tools", ("vite",)),
    SkillEntry("Webpack", "developer_tools", ("webpack",)),
    SkillEntry("Pytest", "developer_tools", ("pytest",)),
    SkillEntry("Jest", "developer_tools", ("jest",)),
    SkillEntry("Terraform", "developer_tools", ("terraform",)),
    SkillEntry("Nginx", "developer_tools", ("nginx",)),
    SkillEntry("Alembic", "developer_tools", ("alembic",)),
    SkillEntry("Power BI", "developer_tools", ("power bi", "powerbi")),
    SkillEntry("Tableau", "developer_tools", ("tableau",)),
    SkillEntry("Excel", "developer_tools", ("microsoft excel", "excel")),

    # Soft Skills
    SkillEntry("Communication", "soft_skills", ("communication", "written communication", "verbal communication")),
    SkillEntry("Leadership", "soft_skills", ("leadership", "team lead", "led a team")),
    SkillEntry("Teamwork", "soft_skills", ("teamwork", "collaboration", "cross-functional", "collaborated")),
    SkillEntry("Problem Solving", "soft_skills", ("problem solving", "problem-solving", "analytical thinking")),
    SkillEntry("Time Management", "soft_skills", ("time management", "prioritization")),
    SkillEntry("Agile", "soft_skills", ("agile", "scrum", "kanban")),
    SkillEntry("Mentoring", "soft_skills", ("mentoring", "mentorship")),
    SkillEntry("Adaptability", "soft_skills", ("adaptability", "fast learner")),
)

SKILL_BY_CANONICAL: dict[str, SkillEntry] = {entry.canonical: entry for entry in SKILL_TAXONOMY}


def _compile_alias_pattern(alias: str, case_sensitive: bool) -> re.Pattern[str]:
    escaped = re.escape(alias)
    # Guard symbols like C++, C#, .NET against standard \b edge failures
    prefix = r"(?<![A-Za-z0-9_])"
    suffix = r"(?![A-Za-z0-9_+])"
    # Prevent "C" from matching "C++" or "C#"
    if alias == "C":
        suffix = r"(?![A-Za-z0-9_+#])"
    if alias == "Java":
        suffix = r"(?![A-Za-z0-9_])"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(f"{prefix}{escaped}{suffix}", flags)


_COMPILED_SKILL_PATTERNS: list[tuple[SkillEntry, list[re.Pattern[str]]]] = [
    (entry, [_compile_alias_pattern(a, entry.case_sensitive) for a in entry.aliases])
    for entry in SKILL_TAXONOMY
]


def _extra_guards_pass(entry: SkillEntry, text: str, match: re.Match[str]) -> bool:
    """Prevent false positives on short ambiguous single-letter or common aliases."""
    matched_raw = match.group(0)
    if entry.canonical == "C":
        # Require programming context nearby (e.g., "C,", "C/", "C++", "C and")
        window = text[max(0, match.start() - 12): match.end() + 16]
        return bool(re.search(r"(?:,\s*C\b|\bC\s*,|\bC/|\bC\s+and\b|\bC\s+programming\b)", window))
    if entry.canonical == "R":
        window = text[max(0, match.start() - 12): match.end() + 16]
        return bool(re.search(r"(?:,\s*R\b|\bR\s*,|\bR\s+and\b|\bRStudio\b|\bR\s+programming\b)", window))
    if entry.canonical == "Go" and matched_raw == "Go":
        window = text[max(0, match.start() - 12): match.end() + 16]
        # Avoid matching English "Go to", "Go live"
        if re.match(r"Go\s+(?:to|live|through|beyond|from|with)\b", text[match.start(): match.end() + 14]):
            return False
        return bool(re.search(r"(?:,\s*Go\b|\bGo\s*,|\bGo\s*/|\bGo\s+and\b|\bGolang\b|\bGo\s+backend\b)", window))
    if entry.canonical == "Java" and re.match(r"script", text[match.end(): match.end() + 6], re.I):
        return False
    return True


def extract_skills_from_text(text: str) -> dict[str, list[str]]:
    """Extract normalized canonical skills grouped by category from free text."""
    found: dict[str, list[str]] = {
        "programming_languages": [],
        "frameworks": [],
        "libraries": [],
        "databases": [],
        "cloud_platforms": [],
        "developer_tools": [],
        "soft_skills": [],
    }
    if not text:
        return found

    for entry, patterns in _COMPILED_SKILL_PATTERNS:
        for pat in patterns:
            hit = False
            for match in pat.finditer(text):
                if _extra_guards_pass(entry, text, match):
                    hit = True
                    break
            if hit:
                found[entry.category].append(entry.canonical)
                break
    return found


def flatten_skills(grouped: dict[str, list[str]], include_soft: bool = True) -> list[str]:
    """Return deduplicated ordered canonical skill list."""
    result: list[str] = []
    for cat, items in grouped.items():
        if not include_soft and cat == "soft_skills":
            continue
        for item in items:
            if item not in result:
                result.append(item)
    return result


def find_skill_mentions_in_text(skill_name: str, text: str) -> list[str]:
    """Return lines in `text` that genuinely mention the normalized skill or its aliases."""
    entry = SKILL_BY_CANONICAL.get(skill_name)
    if entry is None or not text:
        return []
    patterns = [_compile_alias_pattern(a, entry.case_sensitive) for a in entry.aliases]
    matching_lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        for pat in patterns:
            match = pat.search(line)
            if match and _extra_guards_pass(entry, line, match):
                matching_lines.append(line)
                break
    return matching_lines
