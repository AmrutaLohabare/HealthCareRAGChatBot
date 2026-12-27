"""
Offline fixtures: the real ingest / RAG / API code runs, but OpenAI is replaced
by local fakes. The project is copied to a temp folder, so the tests never read
your .env or touch your chroma_db.
"""
import importlib
import re
import shutil
import sys
import zlib
from pathlib import Path
from types import SimpleNamespace

import langchain_openai
import pytest
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

ROOT = Path(__file__).resolve().parent.parent
FILES = ["ingest.py", "rag_bot.py", "app.py", "bot_provider.py", "companyFAQ.txt"]
SECRETS = ["OPENAI_API_KEY", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY",
           "LANGFUSE_HOST", "LANGFUSE_BASE_URL"]


class WordEmbeddings(Embeddings):
    """Bag-of-words vectors: texts that share words end up close together."""

    def __init__(self, **kwargs):
        pass

    def embed_query(self, text):
        vector = [0.0] * 1024
        for word in set(re.findall(r"[a-z]{4,}", text.lower())):
            vector[zlib.crc32(word.encode()) % 1024] = 1.0
        length = sum(vector) ** 0.5 or 1.0  # normalise, so short chunks get no advantage
        return [v / length for v in vector]

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]


def echo_llm(**kwargs):
    """Fake chat model: replies with the prompt it was given."""
    return RunnableLambda(lambda prompt: AIMessage(content=prompt.to_string()))


@pytest.fixture(scope="session")
def bot(tmp_path_factory):
    project = tmp_path_factory.mktemp("project")
    for name in FILES:
        shutil.copy(ROOT / name, project / name)

    with pytest.MonkeyPatch.context() as mp:
        for name in SECRETS:
            mp.delenv(name, raising=False)
        mp.setenv("OPENAI_API_KEY", "offline-test")
        mp.setattr(langchain_openai, "OpenAIEmbeddings", WordEmbeddings)
        mp.setattr(langchain_openai, "ChatOpenAI", echo_llm)
        mp.syspath_prepend(str(project))
        # start from another folder: the code must find its files by itself
        mp.chdir(tmp_path_factory.mktemp("elsewhere"))

        modules = ["ingest", "rag_bot", "app", "bot_provider"]
        for name in modules:
            sys.modules.pop(name, None)
        yield SimpleNamespace(
            project=project, **{name: importlib.import_module(name) for name in modules}
        )
