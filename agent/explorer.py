import os
import glob


def detect_language(repo_path):
    markers = {
        "python": ["requirements.txt", "setup.py", "pyproject.toml", "setup.cfg"],
        "javascript": ["package.json", "jsconfig.json"],
        "typescript": ["tsconfig.json", "package.json"],
        "go": ["go.mod", "go.sum"],
        "rust": ["Cargo.toml"],
        "ruby": ["Gemfile"],
    }
    for lang, files in markers.items():
        for f in files:
            if os.path.exists(os.path.join(repo_path, f)):
                return lang
    return "unknown"


def detect_framework(repo_path, language):
    if language == "python":
        for f in ["requirements.txt", "pyproject.toml"]:
            full = os.path.join(repo_path, f)
            if os.path.exists(full):
                with open(full, "r", encoding="utf-8", errors="replace") as fh:
                    content = fh.read()
                if "flask" in content.lower():
                    return "Flask"
                if "django" in content.lower():
                    return "Django"
                if "fastapi" in content.lower():
                    return "FastAPI"
                return "Python"
    if language == "javascript":
        pkg_path = os.path.join(repo_path, "package.json")
        if os.path.exists(pkg_path):
            with open(pkg_path, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            if "express" in content.lower():
                return "Express"
            if "fastify" in content.lower():
                return "Fastify"
            return "Node.js"
    return language


def find_entry_point(repo_path, language):
    candidates = {
        "python": ["app.py", "main.py", "manage.py", "server.py"],
        "javascript": ["server.js", "app.js", "index.js", "main.js"],
        "typescript": ["server.ts", "app.ts", "index.ts"],
        "go": ["main.go"],
        "rust": ["src/main.rs"],
    }
    for name in candidates.get(language, []):
        if os.path.exists(os.path.join(repo_path, name)):
            return name
    return None


def find_source_tree(repo_path, language):
    source_dirs = []
    for name in ["src", "app", "lib", "modules", "controllers", "routes", "models"]:
        full = os.path.join(repo_path, name)
        if os.path.isdir(full):
            source_dirs.append(name)
    return source_dirs


def find_files(repo_path, pattern):
    matches = glob.glob(os.path.join(repo_path, "**", pattern), recursive=True)
    return [os.path.relpath(m, repo_path) for m in matches]


def analyze_repo(repo_path, task, llm_client):
    from llm import LLMClient
    assert isinstance(llm_client, LLMClient)

    language = detect_language(repo_path)
    framework = detect_framework(repo_path, language)
    entry_point = find_entry_point(repo_path, language)
    source_tree = find_source_tree(repo_path, language)

    all_files = []
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", ".venv", "venv")]
        for f in sorted(files):
            rel = os.path.relpath(os.path.join(root, f), repo_path)
            all_files.append(rel)

    route_files = [f for f in all_files if "route" in f.lower() and f.endswith((".js", ".ts", ".py"))]
    controller_files = [f for f in all_files if "controller" in f.lower() and f.endswith((".js", ".ts", ".py"))]
    model_files = [f for f in all_files if "model" in f.lower() and f.endswith((".js", ".ts", ".py"))]
    config_files = [f for f in all_files if f.endswith((".json", ".yaml", ".yml", ".toml", ".cfg", ".ini")) and "package" not in f.lower()]

    prompt_path = os.path.join(os.path.dirname(__file__), "prompts", "repository_analysis.md")
    with open(prompt_path, "r", encoding="utf-8") as fh:
        template = fh.read()

    prompt = template.replace("{repo_path}", repo_path).replace("{task}", task)

    messages = [
        {"role": "system", "content": "You are a code analysis expert. Analyze the repository structure and return a structured markdown analysis."},
        {"role": "user", "content": prompt},
    ]

    analysis = llm_client.chat(messages, temperature=0.3)

    return {
        "analysis": analysis,
        "language": language,
        "framework": framework,
        "entry_point": entry_point,
        "source_tree": source_tree,
        "route_files": route_files,
        "controller_files": controller_files,
        "model_files": model_files,
        "config_files": config_files,
        "all_files": all_files,
    }


class Explorer:

    def run(self, context):
        print("Exploring...")
        repo_path = context["repo_path"]
        task = context["task"]
        llm_client = context["llm"]

        result = analyze_repo(repo_path, task, llm_client)

        output_dir = context.get("output_dir", "agent-output")
        os.makedirs(output_dir, exist_ok=True)
        analysis_path = os.path.join(output_dir, "analysis.md")
        with open(analysis_path, "w", encoding="utf-8") as fh:
            fh.write(result["analysis"])

        context["analysis"] = result["analysis"]
        context["explorer_result"] = result
        return context