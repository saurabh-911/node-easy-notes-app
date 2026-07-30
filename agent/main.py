#!/usr/bin/env python3
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from llm import LLMClient, OpenRouterClient
from explorer import Explorer
from planner import Planner
from executor import Executor
from validator import Validator
from summarizer import Summarizer


def main():
    parser = argparse.ArgumentParser(description="AI Coding Agent")
    parser.add_argument("--repo", required=True, help="Path to the target repository")
    parser.add_argument("--task", required=True, help="Natural language task description")
    parser.add_argument("--output", default="agent-output", help="Output directory for agent artifacts")
    parser.add_argument("--model", default="openai/gpt-4o-mini", help="LLM model identifier")
    parser.add_argument("--api-key", default=None, help="API key (defaults to OPENROUTER_API_KEY env var)")
    args = parser.parse_args()

    repo_path = os.path.abspath(args.repo)
    output_dir = args.output
    task = args.task

    if not os.path.isdir(repo_path):
        print("Error: Repository path does not exist: " + repo_path, file=sys.stderr)
        sys.exit(1)

    api_key = args.api_key or os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("Error: No API key provided. Use --api-key or set OPENROUTER_API_KEY environment variable.", file=sys.stderr)
        sys.exit(1)

    llm_client = OpenRouterClient(api_key=api_key, model=args.model)

    context = {
        "repo_path": repo_path,
        "task": task,
        "output_dir": output_dir,
        "llm": llm_client,
    }

    explorer = Explorer()
    context = explorer.run(context)

    planner = Planner()
    context = planner.run(context)

    executor = Executor()
    context = executor.run(context)

    print("Validating...")
    validator = Validator()
    validation = validator.validate_context(context)
    context["validation"] = validation

    all_passed = all(
        check["passed"]
        for result in validation
        for check in result.get("checks", [])
    )

    summarizer = Summarizer()
    context = summarizer.run(context)

    print("Done.")

    if all_passed:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()