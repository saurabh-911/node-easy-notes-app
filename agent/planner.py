import os


class Planner:

    def run(self, context):
        print("Planning...")
        analysis = context.get("analysis", "")
        task = context.get("task", "")
        llm_client = context["llm"]

        prompt_path = os.path.join(os.path.dirname(__file__), "prompts", "planning.md")
        with open(prompt_path, "r", encoding="utf-8") as fh:
            template = fh.read()

        prompt = template.replace("{analysis}", analysis).replace("{task}", task)

        messages = [
            {"role": "system", "content": "You are a software planning expert. Create a detailed implementation plan."},
            {"role": "user", "content": prompt},
        ]

        plan = llm_client.chat(messages, temperature=0.5)

        output_dir = context.get("output_dir", "agent-output")
        os.makedirs(output_dir, exist_ok=True)
        plan_path = os.path.join(output_dir, "plan.md")
        with open(plan_path, "w", encoding="utf-8") as fh:
            fh.write(plan)

        context["plan"] = plan
        return context