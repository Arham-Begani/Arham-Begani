# Unit 4 agent: how it works

- `agent.py`: the agent. One OpenAI-compatible chat model, a safe calculator,
  read-only web lookup (Wikipedia search/page and public page fetch), and the
  official task attachments (text, code, CSV/TSV, XLSX; images and audio are
  reported as unsupported). Web and file content is wrapped as untrusted data.
- `app.py`: the starter Gradio app, with sign-in and scorer unchanged. It adds a
  **Dry Run (no submission)** button that never calls `/submit`.
- `dry_run.py`: command-line dry run. `--fixtures tests/fixtures/questions.json`
  (local original fixtures) or `--live --limit 3` (official questions, GET only).
- Tests: `python -m unittest -v` (no API key needed; live Wikipedia tests skip offline).

## Space Secrets / Variables (Settings -> Variables and secrets)

| Name | Kind | Required | Default |
|---|---|---|---|
| `MODEL_API_KEY` *or* `HF_TOKEN` | Secret | yes | none |
| `ALLOWED_USERS` | Variable | no | only the Space owner may run the agent |
| `MODEL_ID` | Variable | no | `meta-llama/Llama-3.3-70B-Instruct` |
| `MODEL_BASE_URL` | Variable | no | `https://router.huggingface.co/v1` |
| `MODEL_TIMEOUT`, `TOOL_TIMEOUT`, `QUESTION_TIMEOUT`, `MAX_STEPS`, `MODEL_MAX_TOKENS` | Variable | no | 60, 20, 240, 8, 2048 |

Any OpenAI-compatible provider works. For Google's Gemini API free tier set
`MODEL_API_KEY` to a Google AI Studio key, `MODEL_BASE_URL` to
`https://generativelanguage.googleapis.com/v1beta/openai` and `MODEL_ID` to a
free Gemini model ID listed in AI Studio. Rate-limit replies (HTTP 429) are
retried up to 4 times with capped waits.
