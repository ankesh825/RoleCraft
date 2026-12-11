"""Skill taxonomy, synonym normalization, role profiles, and verified learning resources."""

from __future__ import annotations

from typing import Dict, List

SKILL_CATEGORIES: Dict[str, List[str]] = {
    "Languages": [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust",
        "SQL", "Kotlin", "Swift", "PHP", "Ruby", "R", "Bash", "HTML", "CSS",
    ],
    "Frontend": [
        "React", "Next.js", "Angular", "Vue", "Svelte", "Tailwind CSS", "Redux",
        "Webpack", "Vite", "Accessibility", "Responsive Design",
    ],
    "Backend & APIs": [
        "FastAPI", "Django", "Flask", "Spring Boot", "Node.js", "Express",
        "REST API", "GraphQL", "gRPC", "Microservices", "OAuth2", "JWT",
    ],
    "Databases": [
        "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "NoSQL",
        "Elasticsearch", "Prisma", "Hibernate",
    ],
    "Cloud & DevOps": [
        "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Git",
        "GitHub Actions", "Jenkins", "CI/CD", "Linux", "Nginx", "Prometheus",
    ],
    "Data & AI": [
        "Data Analysis", "Machine Learning", "Deep Learning", "NLP", "LLM",
        "Pandas", "NumPy", "Scikit-Learn", "PyTorch", "TensorFlow", "Power BI",
        "Tableau", "Statistics", "ETL", "Spark",
    ],
    "Testing & Quality": [
        "Pytest", "JUnit", "Jest", "Playwright", "Cypress", "Unit Testing",
        "Integration Testing", "TDD",
    ],
    "Soft Skills": [
        "Communication", "Leadership", "Problem Solving", "Teamwork",
        "Agile", "Scrum", "Project Management", "Mentoring", "Stakeholder Management",
        "System Design",
    ],
}

ALL_SKILLS: List[str] = [skill for skills in SKILL_CATEGORIES.values() for skill in skills]

SKILL_TO_CATEGORY: Dict[str, str] = {
    skill: category for category, skills in SKILL_CATEGORIES.items() for skill in skills
}

SKILL_SYNONYMS: Dict[str, str] = {
    "js": "JavaScript",
    "ecmascript": "JavaScript",
    "ts": "TypeScript",
    "py": "Python",
    "python3": "Python",
    "reactjs": "React",
    "react.js": "React",
    "nextjs": "Next.js",
    "next": "Next.js",
    "vuejs": "Vue",
    "vue.js": "Vue",
    "angularjs": "Angular",
    "nodejs": "Node.js",
    "node": "Node.js",
    "expressjs": "Express",
    "express.js": "Express",
    "springboot": "Spring Boot",
    "spring": "Spring Boot",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "mongo": "MongoDB",
    "k8s": "Kubernetes",
    "restful": "REST API",
    "rest apis": "REST API",
    "restful api": "REST API",
    "ml": "Machine Learning",
    "dl": "Deep Learning",
    "natural language processing": "NLP",
    "large language models": "LLM",
    "sklearn": "Scikit-Learn",
    "scikit learn": "Scikit-Learn",
    "tailwind": "Tailwind CSS",
    "amazon web services": "AWS",
    "google cloud": "GCP",
    "google cloud platform": "GCP",
    "microsoft azure": "Azure",
    "github": "Git",
    "gitlab ci": "CI/CD",
    "continuous integration": "CI/CD",
    "a11y": "Accessibility",
    "wcag": "Accessibility",
    "unit tests": "Unit Testing",
    "automated testing": "Integration Testing",
    "csharp": "C#",
    "cpp": "C++",
    "golang": "Go",
}

ROLE_PROFILES: Dict[str, Dict[str, object]] = {
    "Software Engineer": {
        "required": ["Python", "Java", "SQL", "Git", "REST API", "Unit Testing", "Problem Solving"],
        "preferred": ["Docker", "CI/CD", "TypeScript", "System Design", "Linux", "Agile"],
        "min_years": 1,
        "education": ["bachelor", "b.tech", "b.s", "computer science", "engineering"],
        "summary": "Designs, builds, tests, and maintains reliable software systems end to end.",
        "projects": [
            "Build a tested REST API service with SQLite/PostgreSQL persistence, Docker setup, and CI pipeline.",
            "Implement a CLI or web tool with comprehensive unit/integration tests and benchmarked performance.",
        ],
    },
    "Full Stack Developer": {
        "required": ["JavaScript", "TypeScript", "React", "Node.js", "HTML", "CSS", "SQL", "REST API", "Git"],
        "preferred": ["Next.js", "PostgreSQL", "Docker", "Tailwind CSS", "Jest", "CI/CD"],
        "min_years": 1,
        "education": ["bachelor", "b.tech", "computer science", "information technology"],
        "summary": "Delivers responsive frontend interfaces backed by secure APIs and relational databases.",
        "projects": [
            "Ship a full-stack SaaS CRUD app with role-based auth, PostgreSQL schema, and Playwright tests.",
            "Build an accessible dashboard UI consuming a paginated REST or GraphQL backend.",
        ],
    },
    "Backend Developer": {
        "required": ["Python", "SQL", "PostgreSQL", "REST API", "Docker", "Git", "Unit Testing"],
        "preferred": ["FastAPI", "Java", "Spring Boot", "Redis", "Kubernetes", "Microservices", "CI/CD"],
        "min_years": 1,
        "education": ["bachelor", "b.tech", "computer science", "software engineering"],
        "summary": "Architects APIs, data models, authentication flows, and scalable server-side services.",
        "projects": [
            "Design an auth-protected FastAPI/Spring Boot service with rate limiting, migrations, and OpenAPI docs.",
            "Build an asynchronous job queue worker with Redis and structured observability logging.",
        ],
    },
    "Java Developer": {
        "required": ["Java", "Spring Boot", "SQL", "Git", "REST API", "JUnit"],
        "preferred": ["PostgreSQL", "MySQL", "Docker", "Microservices", "Hibernate", "CI/CD", "Kubernetes"],
        "min_years": 1,
        "education": ["bachelor", "b.tech", "computer science", "information technology"],
        "summary": "Builds enterprise Java backend services using Spring Boot, relational databases, and JUnit.",
        "projects": [
            "Create a Spring Boot microservice with JPA/Hibernate, Flyway migrations, and JUnit 5 integration tests.",
            "Containerize a Java REST service with multi-stage Docker builds and GitHub Actions CI.",
        ],
    },
    "Frontend Developer": {
        "required": ["JavaScript", "TypeScript", "React", "HTML", "CSS", "Git", "Responsive Design"],
        "preferred": ["Next.js", "Tailwind CSS", "Accessibility", "Jest", "Playwright", "Vite"],
        "min_years": 1,
        "education": ["bachelor", "computer science", "design", "engineering"],
        "summary": "Crafts fast, accessible, component-driven web applications with modern CSS and TypeScript.",
        "projects": [
            "Build a WCAG-compliant component library with keyboard navigation, theme tokens, and unit tests.",
            "Create an interactive data visualization workspace with optimized bundle size and Lighthouse audit.",
        ],
    },
    "Data Analyst": {
        "required": ["SQL", "Python", "Data Analysis", "Pandas", "Statistics", "Communication"],
        "preferred": ["Power BI", "Tableau", "NumPy", "ETL", "PostgreSQL", "Scikit-Learn"],
        "min_years": 0,
        "education": ["bachelor", "statistics", "mathematics", "computer science", "economics"],
        "summary": "Transforms raw datasets into validated metrics, dashboards, and business recommendations.",
        "projects": [
            "Publish an end-to-end exploratory SQL + Python cohort retention analysis with reproducible notebooks.",
            "Build a cleaned ETL pipeline feeding an executive KPI dashboard with clear data quality checks.",
        ],
    },
    "Machine Learning Engineer": {
        "required": ["Python", "Machine Learning", "Scikit-Learn", "Pandas", "NumPy", "SQL", "Git"],
        "preferred": ["PyTorch", "TensorFlow", "Deep Learning", "NLP", "LLM", "Docker", "FastAPI"],
        "min_years": 1,
        "education": ["bachelor", "master", "computer science", "data science", "mathematics"],
        "summary": "Trains, evaluates, and deploys ML/NLP models into reliable production inference pipelines.",
        "projects": [
            "Deploy a Scikit-Learn or PyTorch classifier behind a FastAPI service with evaluation metrics and drift checks.",
            "Build a semantic document retrieval / NLP evaluation harness comparing baseline TF-IDF vs. embeddings.",
        ],
    },
    "DevOps / Cloud Engineer": {
        "required": ["Linux", "Docker", "Kubernetes", "CI/CD", "Git", "AWS", "Terraform"],
        "preferred": ["GitHub Actions", "Python", "Bash", "Nginx", "Prometheus", "GCP", "Azure"],
        "min_years": 1,
        "education": ["bachelor", "computer science", "information technology", "engineering"],
        "summary": "Automates cloud infrastructure, CI/CD delivery, container orchestration, and observability.",
        "projects": [
            "Provision a reproducible VPC + container deployment using Terraform modules and GitHub Actions.",
            "Set up Prometheus/alerting dashboards and zero-downtime rolling deployments for a sample service.",
        ],
    },
}

LEARNING_RESOURCES: Dict[str, Dict[str, str]] = {
    "Python": {"title": "Official Python Documentation & Tutorial", "url": "https://docs.python.org/3/tutorial/", "provider": "Python.org"},
    "Java": {"title": "Dev.java Official Learning Path", "url": "https://dev.java/learn/", "provider": "Oracle / OpenJDK"},
    "Spring Boot": {"title": "Spring Boot Guides", "url": "https://spring.io/guides", "provider": "Spring"},
    "JavaScript": {"title": "MDN JavaScript Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "provider": "MDN"},
    "TypeScript": {"title": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/handbook/intro.html", "provider": "TypeScript"},
    "React": {"title": "React Official Learn Docs", "url": "https://react.dev/learn", "provider": "React"},
    "SQL": {"title": "PostgreSQL Tutorial & SQLBolt", "url": "https://www.postgresql.org/docs/current/tutorial.html", "provider": "PostgreSQL"},
    "PostgreSQL": {"title": "PostgreSQL Official Documentation", "url": "https://www.postgresql.org/docs/", "provider": "PostgreSQL"},
    "Docker": {"title": "Docker Get Started Guide", "url": "https://docs.docker.com/get-started/", "provider": "Docker"},
    "Kubernetes": {"title": "Kubernetes Basics Tutorial", "url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "provider": "CNCF"},
    "AWS": {"title": "AWS Skill Builder Free Core Courses", "url": "https://skillbuilder.aws/", "provider": "AWS"},
    "Git": {"title": "Pro Git Book (Free Online)", "url": "https://git-scm.com/book/en/v2", "provider": "Git"},
    "REST API": {"title": "RESTful API Design Best Practices", "url": "https://restfulapi.net/", "provider": "REST API"},
    "FastAPI": {"title": "FastAPI User Guide", "url": "https://fastapi.tiangolo.com/tutorial/", "provider": "FastAPI"},
    "Pandas": {"title": "Pandas 10-Minute & User Guide", "url": "https://pandas.pydata.org/docs/user_guide/index.html", "provider": "PyData"},
    "Scikit-Learn": {"title": "Scikit-Learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html", "provider": "Scikit-Learn"},
    "Pytest": {"title": "Pytest Getting Started", "url": "https://docs.pytest.org/en/stable/getting-started.html", "provider": "Pytest"},
    "JUnit": {"title": "JUnit 5 User Guide", "url": "https://junit.org/junit5/docs/current/user-guide/", "provider": "JUnit"},
    "CI/CD": {"title": "GitHub Actions Quickstart", "url": "https://docs.github.com/en/actions/quickstart", "provider": "GitHub"},
    "Terraform": {"title": "HashiCorp Terraform Tutorials", "url": "https://developer.hashicorp.com/terraform/tutorials", "provider": "HashiCorp"},
    "Linux": {"title": "Linux Journey Interactive Guide", "url": "https://linuxjourney.com/", "provider": "Linux Journey"},
    "System Design": {"title": "System Design Primer", "url": "https://github.com/donnemartin/system-design-primer", "provider": "Open Source"},
}

WEAK_PHRASES: List[str] = [
    "responsible for",
    "worked on",
    "helped with",
    "assisted in",
    "duties included",
    "tasked with",
    "involved in",
    "handled",
]

STRONG_ACTION_VERBS: List[str] = [
    "architected", "automated", "built", "configured", "created", "delivered",
    "deployed", "designed", "developed", "engineered", "enhanced", "established",
    "executed", "expanded", "implemented", "improved", "increased", "integrated",
    "launched", "led", "migrated", "modeled", "optimized", "orchestrated",
    "reduced", "refactored", "resolved", "scaled", "shipped", "streamlined",
    "tested", "trained", "validated",
]
