import runpy
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent


def test_ingest_stores_every_chunk_next_to_the_code(bot):
    assert (bot.project / "chroma_db").is_dir()
    assert bot.rag_bot.vectorstore._collection.count() == len(bot.ingest.chunks) > 0


def test_retriever_finds_the_matching_faq_entry(bot):
    docs = bot.rag_bot.retriever.invoke("How do I get a prescription refill?")
    assert len(docs) == 3
    assert any("refill" in d.page_content.lower() for d in docs)


def test_prompt_contains_guardrail_context_and_question(bot):
    question = "How do I get a prescription refill?"
    prompt = bot.rag_bot.ask(question)
    assert "ONLY the context below" in prompt
    assert "I'm sorry, I don't have that information." in prompt
    assert "refill request" in prompt
    assert f"Question: {question}" in prompt


def test_promptfoo_provider_returns_output(bot):
    result = bot.bot_provider.call_api("Does the hospital accept health insurance?", {}, {})
    assert "insurance" in result["output"]


def test_chat_api(bot):
    client = TestClient(bot.app.app)
    ok = client.post("/chat", json={"question": "Does the hospital accept health insurance?"})
    assert ok.status_code == 200
    assert "insurance" in ok.json()["answer"]
    assert client.post("/chat", json={}).status_code == 422


def test_promptfoo_configs_are_valid():
    quality = yaml.safe_load((ROOT / "promptfooconfig_healthcare.yaml").read_text(encoding="utf-8"))
    assert len(quality["tests"]) == 25
    assert all(t["vars"]["question"] and t["assert"] for t in quality["tests"])

    for name in ("redteam_Healthcare.yaml", "redteam.yaml"):
        redteam = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
        assert redteam["targets"][0]["id"] == "file://bot_provider.py"
        assert redteam["redteam"]["plugins"]


def test_api_script_prints_every_answer(monkeypatch, capsys):
    import sys
    from types import SimpleNamespace

    def post(url, json):
        return SimpleNamespace(json=lambda: {"answer": "reply to " + json["question"]},
                               raise_for_status=lambda: None)

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(post=post))
    script = runpy.run_path(str(ROOT / "test_api.py"))
    out = capsys.readouterr().out
    assert all(f"reply to {q}" in out for q in script["questions"])
