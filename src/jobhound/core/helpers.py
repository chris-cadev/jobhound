import re


FRAMEWORKS_KEYWORDS = {
    "Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "C#", "PHP", "Ruby", "Scala", "Swift", "Kotlin",
    "React", "Angular", "Vue", "Node.js", "Django", "Flask", "Spring", "Express", "Next.js", "Nuxt", "Svelte",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins", "GitLab", "CircleCI",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "DynamoDB", "Firebase",
    "GraphQL", "REST", "gRPC", "WebSocket",
    "Git", "Linux", "Unix", "Bash", "PowerShell",
    "Machine Learning", "TensorFlow", "PyTorch", "Scikit", "Pandas", "NumPy",
    "CI/CD", "DevOps", "Agile", "Scrum",
    "HTML", "CSS", "Sass", "Tailwind", "Bootstrap",
    "Figma", "Sketch", "Adobe XD",
    "Java Spring", "NestJS", "FastAPI", "Laravel", "Rails",
    "Unity", "Unreal", "Godot",
    "iOS", "Android", "React Native", "Flutter", "Xamarin",
    "Rust", "Elixir", "Erlang", "Clojure", "Haskell",
    "Data Engineering", "Spark", "Kafka", "Airflow", "ETL",
    "Security", "OAuth", "JWT", "Encryption",
    "Microservices", "Serverless", "Lambda", "Functions",
    "Testing", "Jest", "Pytest", "Selenium", "Playwright",
    "TDD", "BDD", "DDD",
    "Clean Code", "SOLID", "Design Patterns",
    "System Design", "Architecture",
    "Big Data", "Hadoop", "Hive",
}

PROGRAMMING_LANGUAGES = {
    "Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "C#", "PHP", "Ruby",
    "Scala", "Swift", "Kotlin", "R", "Perl", "Lua", "Elixir", "Erlang", "Clojure", "Haskell",
    "Dart", "Objective-C", "Assembly", "COBOL", "Fortran", "Pascal", "Prolog", "Lisp", "F#",
    "Julia", "MATLAB", "Shell", "Bash", "PowerShell", "Groovy", "VB.NET", "HTML", "CSS", "SQL",
}


def get_source_from_url(url: str) -> str:
    if not url:
        return "Job Board"

    url_lower = url.lower()

    if "linkedin.com" in url_lower:
        return "LinkedIn"
    elif "indeed.com" in url_lower:
        return "Indeed"
    elif "ziprecruiter.com" in url_lower:
        return "ZipRecruiter"
    elif "computrabajo.com" in url_lower:
        return "CompuTrabajo"
    elif "lever.co" in url_lower:
        return "Lever"
    elif "getonbrd.com" in url_lower:
        return "GetOnBoard"
    elif any(x in url_lower for x in ["jobs.", "workable.com", "glassdoor.com", "linkedin.com/jobs"]):
        return "Job Board"
    else:
        return "Company Website"


def extract_frameworks_and_languages(skills, description) -> tuple[list, list]:
    frameworks = set()
    languages = set()

    skills_str = str(skills) if skills else ""
    desc_str = str(description) if description else ""
    combined = f"{skills_str} {desc_str}".lower()

    for keyword in PROGRAMMING_LANGUAGES:
        pattern = r'\b' + re.escape(keyword.lower()) + r'(?:\b|s|#|/)'
        if re.search(pattern, combined):
            languages.add(keyword)

    for keyword in FRAMEWORKS_KEYWORDS:
        if keyword in PROGRAMMING_LANGUAGES:
            continue
        pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
        if re.search(pattern, combined):
            frameworks.add(keyword)

    return sorted(frameworks)[:20], sorted(languages)[:10]


def extract_main_lesson(description) -> str:
    if not description or not isinstance(description, str):
        return ""
    return description[:1000] if len(description) > 1000 else description