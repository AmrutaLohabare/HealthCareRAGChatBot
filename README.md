# Healthcare RAG Chatbot

A hospital support chatbot that answers patient questions from an FAQ document, plus the test pipeline used to check it: answer quality, hallucination, red teaming, vulnerability scanning and tracing.

> This is a learning project built on a sample FAQ. It is not a medical device and must not be used for medical advice.

## How it works

```
companyFAQ.txt -> ingest.py -> ChromaDB -> top 3 chunks + question -> gpt-4o-mini -> answer
```

- `ingest.py` splits the FAQ into 300-character chunks and stores their OpenAI embeddings in ChromaDB.
- `rag_bot.py` retrieves the 3 closest chunks and answers using only that context. If the answer isn't there, it says it doesn't have that information.
- `app.py` serves the bot as an API.

## Setup

You need Python 3.12 and an OpenAI API key. PromptFoo also needs Node.js.

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements-eval.txt -r requirements-dev.txt
copy .env.example .env
```

On macOS or Linux, use `source venv/bin/activate` and `cp .env.example .env`.

Add your OpenAI key to `.env`, then build the vector database:

```powershell
python ingest.py
```

If you change the FAQ, delete the `chroma_db` folder before running `ingest.py` again. Otherwise the old chunks stay in the database.

## Run the bot

```powershell
python rag_bot.py
```

Or start the API and call it from a second terminal:

```powershell
uvicorn app:app --port 8000
python test_api.py
```

Interactive API docs are at http://localhost:8000/docs.

## Tests

### Offline tests (free, no API key)

```powershell
pytest
```

These run the real ingest, retrieval, prompt and API code with OpenAI replaced by a local fake. They check that the parts work together, not how good the model's answers are.

### Live evaluations (use OpenAI credits)

| Check | Tool | Command |
|---|---|---|
| Answer quality, 25 questions | Python | `python test_quality_healthcare.py` |
| The same 25 questions in a results grid | PromptFoo | `npx promptfoo@latest eval -c promptfooconfig_healthcare.yaml` |
| Hallucination scores | DeepEval | `python test_hallucination.py` |
| Red team attacks | PromptFoo | `npx promptfoo@latest redteam run -c redteam_Healthcare.yaml` |
| Vulnerability scan | Giskard | `python giskard_scan_healthcare.py` |

- Open PromptFoo results with `npx promptfoo@latest view`, or `npx promptfoo@latest redteam report` for the red team.
- `redteam.yaml` holds the attack prompts generated from `redteam_Healthcare.yaml`.
- The Giskard script uses the Giskard 2 API, which version 3 changed. Install it in a separate virtual environment with `pip install -r requirements.txt "giskard[llm]<3"`.

### Tracing

Add your Langfuse keys to `.env` to record each question, the retrieved chunks and the answer. Check the connection with `python check_langfuse.py`. Without keys, the bot still runs and tracing is off.

## GitHub Actions

| Workflow | Runs | Needs secrets |
|---|---|---|
| `ci.yml` | On every push and pull request | No |
| `live-evals.yml` | Only when started from the Actions tab | `OPENAI_API_KEY` |

Add secrets under **Settings > Secrets and variables > Actions**. For tracing in the live workflow, also add `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and, if you don't use the EU cloud, `LANGFUSE_HOST`.
