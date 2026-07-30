# AI Coding Agent

A reusable, LLM-driven Python agent that explores, plans, implements, validates, and summarizes code changes in a repository.

## Usage

```bash
python agent/main.py \
    --repo <path-to-target-repo> \
    --task "<natural language description>" \
    [--output agent-output/] \
    [--model openai/gpt-4o-mini] \
    [--api-key KEY]
```

## Requirements

- Python 3.8+
- `OPENROUTER_API_KEY` environment variable or `--api-key` argument

## Directory Structure

```
agent/
├── main.py                  # CLI entry point
├── llm.py                   # LLM abstraction (LLMClient + OpenRouterClient)
├── explorer.py              # Stage 1: repository inspection
├── planner.py               # Stage 2: plan generation
├── executor.py              # Stage 3: file modifications via LLM
├── validator.py             # Stage 4: change validation
├── summarizer.py            # Stage 5: execution summary
├── prompts/                 # Prompt templates for each stage
│   ├── repository_analysis.md
│   ├── planning.md
│   ├── implementation.md
│   ├── validation.md
│   └── summary.md
├── requirements.txt
└── README.md
```

## How It Works

1. **Explorer** — walks the target repo, detects language/framework/structure, calls the LLM to analyze
2. **Planner** — reads the analysis, calls the LLM to generate a step-by-step implementation plan
3. **Executor** — reads the plan, modifies files via LLM with complete-file-overwrite strategy, validates before writing
4. **Validator** — checks modified files for syntax validity and structural preservation
5. **Summarizer** — generates a structured markdown summary of the entire execution

## License

MIT