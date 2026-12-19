"""Related-skill graph (non-equivalent!) and verified official learning resources.

IMPORTANT:
- Related technologies help identify 'partially matched' gaps (e.g., React vs Next.js),
  never claiming they are equivalent.
- Only real, established official documentation / reference URLs are included.
"""

from typing import Any

RELATED_SKILLS: dict[str, tuple[str, ...]] = {
    "Next.js": ("React", "JavaScript", "TypeScript"),
    "React": ("JavaScript", "TypeScript", "Next.js", "HTML", "CSS"),
    "Vue.js": ("JavaScript", "TypeScript", "HTML", "CSS"),
    "Angular": ("TypeScript", "JavaScript", "HTML", "CSS"),
    "TypeScript": ("JavaScript",),
    "JavaScript": ("TypeScript",),
    "Express.js": ("Node.js", "JavaScript", "REST API"),
    "Node.js": ("JavaScript", "TypeScript", "Express.js"),
    "FastAPI": ("Python", "REST API", "Pydantic"),
    "Django": ("Python", "REST API", "SQL"),
    "Flask": ("Python", "REST API"),
    "Spring Boot": ("Java", "REST API"),
    "PostgreSQL": ("SQL", "MySQL", "SQLite"),
    "MySQL": ("SQL", "PostgreSQL", "SQLite"),
    "SQL": ("PostgreSQL", "MySQL", "SQLite"),
    "Kubernetes": ("Docker", "Linux", "CI/CD"),
    "Docker": ("Linux", "Kubernetes", "CI/CD"),
    "PyTorch": ("Python", "Deep Learning", "Machine Learning", "NumPy"),
    "TensorFlow": ("Python", "Deep Learning", "Machine Learning", "Keras"),
    "scikit-learn": ("Python", "Machine Learning", "NumPy", "Pandas"),
    "Tailwind CSS": ("CSS", "HTML"),
    "GraphQL": ("REST API",),
}

# Verified official documentation & well-known reference resources (no invented URLs)
VERIFIED_RESOURCES: dict[str, list[dict[str, Any]]] = {
    "JavaScript": [
        {
            "title": "MDN JavaScript Guide",
            "provider": "MDN Web Docs",
            "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "TypeScript": [
        {
            "title": "TypeScript Handbook",
            "provider": "TypeScript",
            "url": "https://www.typescriptlang.org/docs/handbook/intro.html",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "React": [
        {
            "title": "React Learn Guide",
            "provider": "React Official Docs",
            "url": "https://react.dev/learn",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Next.js": [
        {
            "title": "Next.js Documentation",
            "provider": "Vercel / Next.js",
            "url": "https://nextjs.org/docs",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Node.js": [
        {
            "title": "Node.js Learn Guides",
            "provider": "OpenJS Foundation",
            "url": "https://nodejs.org/en/learn",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Python": [
        {
            "title": "Official Python Tutorial",
            "provider": "Python Software Foundation",
            "url": "https://docs.python.org/3/tutorial/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "FastAPI": [
        {
            "title": "FastAPI Tutorial — User Guide",
            "provider": "FastAPI",
            "url": "https://fastapi.tiangolo.com/tutorial/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "PostgreSQL": [
        {
            "title": "PostgreSQL Documentation",
            "provider": "PostgreSQL Global Development Group",
            "url": "https://www.postgresql.org/docs/current/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "SQL": [
        {
            "title": "PostgreSQL SQL Tutorial",
            "provider": "PostgreSQL",
            "url": "https://www.postgresql.org/docs/current/tutorial-sql.html",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Docker": [
        {
            "title": "Docker Get Started",
            "provider": "Docker Docs",
            "url": "https://docs.docker.com/get-started/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Kubernetes": [
        {
            "title": "Kubernetes Basics",
            "provider": "Kubernetes",
            "url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Git": [
        {
            "title": "Pro Git Book",
            "provider": "Git Official",
            "url": "https://git-scm.com/book/en/v2",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Tailwind CSS": [
        {
            "title": "Tailwind CSS Documentation",
            "provider": "Tailwind Labs",
            "url": "https://tailwindcss.com/docs",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Pytest": [
        {
            "title": "pytest Getting Started",
            "provider": "pytest",
            "url": "https://docs.pytest.org/en/stable/getting-started.html",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "Redis": [
        {
            "title": "Redis Documentation",
            "provider": "Redis",
            "url": "https://redis.io/docs/latest/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "MongoDB": [
        {
            "title": "MongoDB Manual",
            "provider": "MongoDB",
            "url": "https://www.mongodb.com/docs/manual/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "AWS": [
        {
            "title": "AWS Documentation",
            "provider": "Amazon Web Services",
            "url": "https://docs.aws.amazon.com/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "scikit-learn": [
        {
            "title": "scikit-learn User Guide",
            "provider": "scikit-learn",
            "url": "https://scikit-learn.org/stable/user_guide.html",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
    "PyTorch": [
        {
            "title": "PyTorch Tutorials",
            "provider": "PyTorch",
            "url": "https://pytorch.org/tutorials/",
            "resource_type": "official_docs",
            "cost": "free",
            "verified_resource": True,
        }
    ],
}


def get_verified_resources(skill_name: str) -> list[dict[str, Any]]:
    """Return verified official documentation resources for a skill (never invents URLs)."""
    resources = VERIFIED_RESOURCES.get(skill_name)
    if resources:
        return [dict(r, skill=skill_name) for r in resources]
    return [
        {
            "title": f"Search official {skill_name} documentation",
            "provider": "Suggested Study Step",
            "url": None,
            "resource_type": "suggested_search",
            "cost": "unknown",
            "verified_resource": False,
            "skill": skill_name,
        }
    ]
