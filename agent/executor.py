import os
import json
from validator import Validator


class Executor:

    def run(self, context):
        print("Executing...")
        plan = context.get("plan", "")
        llm_client = context["llm"]
        repo_path = context.get("repo_path", "")
        validator = Validator()

        output_dir = context.get("output_dir", "agent-output")
        plan_path = os.path.join(output_dir, "plan.md")

        if not os.path.exists(plan_path):
            return {"modifications": [], "error": "Plan file not found"}

        with open(plan_path, "r", encoding="utf-8") as fh:
            plan_content = fh.read()

        files_to_modify = self._extract_files_from_plan(plan_content)

        if not files_to_modify:
            files_to_modify = self._extract_files_from_analysis(context.get("analysis", ""), plan_content)

        modifications = []

        for file_info in files_to_modify:
            file_path = file_info.get("path", file_info) if isinstance(file_info, dict) else file_info
            abs_path = os.path.join(repo_path, file_path)

            if not os.path.exists(abs_path):
                modifications.append({"file_path": file_path, "success": False, "error": "File not found"})
                continue

            with open(abs_path, "r", encoding="utf-8") as fh:
                original_content = fh.read()

            result = self._execute_file(
                file_path,
                original_content,
                plan_content,
                llm_client,
                context.get("language", "javascript"),
            )

            modifications.append(result)

            if result["success"]:
                backup = original_content
                try:
                    with open(abs_path, "w", encoding="utf-8") as fh:
                        fh.write(result["content"])

                    validation = validator.validate_file(
                        abs_path,
                        result["content"],
                        original_content,
                        plan_content,
                        context.get("language", "javascript"),
                    )

                    if not validation["passed"]:
                        with open(abs_path, "w", encoding="utf-8") as fh:
                            fh.write(backup)
                        result["success"] = False
                        result["error"] = "Post-write validation failed: " + str(validation["checks"])
                except Exception as write_err:
                    with open(abs_path, "w", encoding="utf-8") as fh:
                        fh.write(backup)
                    result["success"] = False
                    result["error"] = str(write_err)

        context["modifications"] = modifications
        return {"modifications": modifications}

    def _extract_files_from_plan(self, plan_content):
        files = []
        for line in plan_content.split("\n"):
            stripped = line.strip()
            if stripped.startswith("-") or stripped.startswith("*") or stripped.startswith("1.") or stripped.startswith("2.") or stripped.startswith("3."):
                candidates = stripped.split(" ")
                for candidate in candidates:
                    if any(candidate.endswith(ext) for ext in [".js", ".ts", ".py", ".json", ".md", ".jsx", ".tsx"]):
                        candidate = candidate.strip("`")
                        if "/" in candidate or candidate.endswith(".md"):
                            files.append(candidate)
        return files

    def _extract_files_from_analysis(self, analysis, plan_content):
        files = []
        combined = analysis + "\n" + plan_content
        for line in combined.split("\n"):
            stripped = line.strip()
            if stripped.startswith("`") and stripped.endswith("`") and len(stripped) > 2:
                files.append(stripped.strip("`"))
            elif "/" in stripped and (stripped.endswith(".js") or stripped.endswith(".py") or stripped.endswith(".ts")):
                files.append(stripped)
        return files

    def _execute_file(self, file_path, original_content, plan_content, llm_client, language):
        prompt_path = os.path.join(os.path.dirname(__file__), "prompts", "implementation.md")
        with open(prompt_path, "r", encoding="utf-8") as fh:
            template = fh.read()

        prompt = template.replace("{plan}", plan_content).replace("{file_path}", file_path).replace("{original_content}", original_content).replace("{language}", language)

        messages = [
            {"role": "system", "content": "You are an expert code editor applying a plan to a specific file."},
            {"role": "user", "content": prompt},
        ]

        content = llm_client.chat(messages, temperature=0.4)

        if content.strip():
            return {"file_path": file_path, "success": True, "content": content, "error": None}
        else:
            return {"file_path": file_path, "success": False, "content": original_content, "error": "LLM returned empty response"}
