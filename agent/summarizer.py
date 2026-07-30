import os


class Summarizer:

    def run(self, context):
        print("Generating summary...")
        analysis = context.get("analysis", "")
        plan = context.get("plan", "")
        modifications = context.get("modifications", [])
        validation = context.get("validation", {})

        prompt_path = os.path.join(os.path.dirname(__file__), "prompts", "summary.md")
        with open(prompt_path, "r", encoding="utf-8") as fh:
            template = fh.read()

        modifications_str = self._format_modifications(modifications)
        validation_str = self._format_validation(validation)

        prompt = template.replace("{task}", context.get("task", "")).replace("{analysis}", analysis).replace("{plan}", plan).replace("{modifications}", modifications_str).replace("{validation}", validation_str)

        messages = [
            {"role": "system", "content": "You are a code modification summarizer. Write a clear, factual summary."},
            {"role": "user", "content": prompt},
        ]

        summary = context["llm"].chat(messages, temperature=0.5)

        output_dir = context.get("output_dir", "agent-output")
        os.makedirs(output_dir, exist_ok=True)
        summary_path = os.path.join(output_dir, "summary.md")
        with open(summary_path, "w", encoding="utf-8") as fh:
            fh.write(summary)

        context["summary"] = summary
        return context

    def _format_modifications(self, modifications):
        if not modifications:
            return "No modifications made."
        lines = []
        for mod in modifications:
            status = "SUCCESS" if mod.get("success") else "FAILED"
            error = mod.get("error") or ""
            lines.append(f"- [{status}] {mod.get('file_path', 'unknown')} {error}")
        return "\n".join(lines)

    def _format_validation(self, validation):
        if isinstance(validation, dict) and "checks" in validation:
            lines = []
            for check in validation.get("checks", []):
                status = "PASS" if check.get("passed") else "FAIL"
                lines.append(f"  - [{status}] {check.get('name', 'unknown')}: {check.get('message', '')}")
            return "\n".join(lines)
        if isinstance(validation, list) and validation:
            lines = []
            for v in validation:
                lines.append(self._format_validation(v))
            return "\n".join(lines)
        return "No validation results available."