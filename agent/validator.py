import os
import ast
import json
import re


class Validator:

    def validate_file(self, file_path, modified_content, original_content, plan_content, language):
        checks = []

        checks.append(self._check_non_empty(file_path, modified_content))
        checks.append(self._check_syntax(file_path, modified_content, language))
        checks.append(self._check_structure_preserved(file_path, modified_content, original_content, language))
        checks.append(self._check_plan_references(file_path, modified_content, plan_content))

        passed = all(c["passed"] for c in checks)

        return {"passed": passed, "checks": checks}

    def validate_context(self, context):
        results = []
        for mod in context.get("modifications", []):
            if mod.get("success"):
                file_path = mod["file_path"]
                repo_path = context.get("repo_path", "")
                abs_path = os.path.join(repo_path, file_path)
                if os.path.exists(abs_path):
                    with open(abs_path, "r", encoding="utf-8") as fh:
                        content = fh.read()
                    result = self.validate_file(
                        file_path,
                        content,
                        context.get("original_files", {}).get(file_path, ""),
                        context.get("plan", ""),
                        context.get("language", "javascript"),
                    )
                    results.append(result)
        return results

    def _check_non_empty(self, file_path, content):
        if content and content.strip():
            return {"name": "non_empty", "passed": True, "message": "Output is non-empty"}
        return {"name": "non_empty", "passed": False, "message": "Output is empty or whitespace-only"}

    def _check_syntax(self, file_path, content, language):
        ext = os.path.splitext(file_path)[1].lower()

        if ext == ".py":
            try:
                compile(content, file_path, "exec")
                return {"name": "syntax_valid", "passed": True, "message": "Valid Python syntax"}
            except SyntaxError as e:
                return {"name": "syntax_valid", "passed": False, "message": f"Syntax error: {e}"}

        if ext in (".js", ".ts", ".jsx", ".tsx"):
            if self._check_js_syntax(content):
                return {"name": "syntax_valid", "passed": True, "message": "Basic JS/TS syntax check passed"}
            return {"name": "syntax_valid", "passed": False, "message": "Basic JS/TS syntax check failed"}

        if ext == ".json":
            try:
                json.loads(content)
                return {"name": "syntax_valid", "passed": True, "message": "Valid JSON"}
            except json.JSONDecodeError as e:
                return {"name": "syntax_valid", "passed": False, "message": f"JSON error: {e}"}

        return {"name": "syntax_valid", "passed": True, "message": f"No syntax checker for {ext}, skipping"}

    def _check_js_syntax(self, content):
        lines = content.split("\n")
        brace_count = 0
        paren_count = 0
        bracket_count = 0
        in_string = False
        string_char = None
        in_template = False

        for i, line in enumerate(lines):
            j = 0
            while j < len(line):
                ch = line[j]

                if in_template:
                    if ch == "`" and line[max(0, j - 1):j + 1] != "\\`":
                        in_template = False
                    elif ch == "$" and j + 1 < len(line) and line[j + 1] == "{":
                        brace_count += 1
                        j += 1
                elif in_string:
                    if ch == "\\":
                        j += 1
                    elif ch == string_char:
                        in_string = False
                        string_char = None
                else:
                    if ch == "'" or ch == '"':
                        if self._is_template_literal(line, j):
                            in_template = True
                        else:
                            in_string = True
                            string_char = ch
                    elif ch == "`":
                        in_template = True
                    elif ch == "{" and line[max(0, j - 1):j + 1] not in ("${", "#{"):
                        brace_count += 1
                    elif ch == "}" and line[max(0, j - 1):j + 1] not in ("}", "}"):
                        brace_count -= 1
                    elif ch == "(":
                        paren_count += 1
                    elif ch == ")":
                        paren_count -= 1
                    elif ch == "[":
                        bracket_count += 1
                    elif ch == "]":
                        bracket_count -= 1

                j += 1

            if brace_count < 0 or paren_count < 0 or bracket_count < 0:
                return False

        return brace_count == 0 and paren_count == 0 and bracket_count == 0

    def _is_template_literal(self, line, pos):
        before = line[:pos]
        backtick_count = before.count("`")
        return backtick_count % 2 == 1

    def _check_structure_preserved(self, file_path, modified_content, original_content, language):
        original_funcs = self._extract_functions(original_content, language)
        original_routes = self._extract_routes(original_content, language)
        original_exports = self._extract_exports(original_content, language)

        modified_funcs = self._extract_functions(modified_content, language)
        modified_routes = self._extract_routes(modified_content, language)
        modified_exports = self._extract_exports(modified_content, language)

        missing_funcs = [f for f in original_funcs if f not in modified_funcs]
        missing_routes = [r for r in original_routes if r not in modified_routes]
        missing_exports = [e for e in original_exports if e not in modified_exports]

        issues = []
        if missing_funcs:
            issues.append(f"Missing functions: {missing_funcs}")
        if missing_routes:
            issues.append(f"Missing routes: {missing_routes}")
        if missing_exports:
            issues.append(f"Missing exports: {missing_exports}")

        if issues:
            return {"name": "structure_preserved", "passed": False, "message": "; ".join(issues)}

        return {"name": "structure_preserved", "passed": True, "message": "All original structures preserved"}

    def _extract_functions(self, content, language):
        funcs = []
        if language == "javascript" or language == "typescript":
            for match in re.finditer(r'(?:exports\.\w+|function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:function|\([^)]*\)\s*=>))', content):
                name = match.group(1) or match.group(2)
                if name:
                    funcs.append(name)
            for match in re.finditer(r'module\.exports\s*=\s*(?:\{([^}]*)\}|(\w+))', content):
                if match.group(1):
                    for name in match.group(1).split(","):
                        name = name.strip().split(":")[0].strip()
                        if name:
                            funcs.append(name)
                if match.group(2):
                    funcs.append(match.group(2))
        elif language == "python":
            for match in re.finditer(r'def\s+(\w+)', content):
                funcs.append(match.group(1))
            for match in re.finditer(r'class\s+(\w+)', content):
                funcs.append(match.group(1))
        return funcs

    def _extract_routes(self, content, language):
        routes = []
        if language == "javascript" or language == "typescript":
            for match in re.finditer(r'(?:app\.|router\.)\s*(get|post|put|delete|patch)\s*\(\s*["\']([^"\']+)["\']', content, re.IGNORECASE):
                routes.append(match.group(2))
        return routes

    def _extract_exports(self, content, language):
        exports = []
        if language == "javascript" or language == "typescript":
            for match in re.finditer(r'exports\.(\w+)\s*=', content):
                exports.append(match.group(1))
            for match in re.finditer(r'module\.exports\s*=\s*\{([^}]*)\}', content):
                for name in match.group(1).split(","):
                    name = name.strip().split(":")[0].strip()
                    if name:
                        exports.append(name)
            for match in re.finditer(r'module\.exports\s*=\s*(\w+)', content):
                exports.append(match.group(1))
            for match in re.finditer(r'export\s+(?:default\s+)?(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)|class\s+(\w+))', content):
                name = match.group(1) or match.group(2) or match.group(3)
                if name:
                    exports.append(name)
        elif language == "python":
            for match in re.finditer(r'def\s+(\w+)', content):
                exports.append(match.group(1))
        return exports

    def _check_plan_references(self, file_path, modified_content, plan_content):
        return {"name": "plan_references", "passed": True, "message": "Plan reference check skipped for individual files"}