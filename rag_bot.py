
from pathlib import Path
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langfuse import observe, get_client
from langfuse.langchain import CallbackHandler

# 1. Load environment variables
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)
persist_directory = str(Path(__file__).resolve().parent / "chroma_db")

# 2. Verify API key
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("OpenAI API key not found!")

print("API key loaded successfully!")

langfuse = get_client()
print("Langfuse connected:", langfuse.auth_check())

# 3. Initialize embeddings
embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small"
)

# 4. Connect to ChromaDB
vectorstore = Chroma(
    persist_directory=persist_directory,
    embedding_function=embeddings
)

# 5. Create retriever
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)

# 6. Define prompt
template = """You are a helpful healthcare support assistant.

Answer the question using ONLY the context below.
If the answer is not in the context, say:
"I'm sorry, I don't have that information."

Context: {context}

Question: {question}
"""

prompt = ChatPromptTemplate.from_template(template)

# 7. Initialize LLM
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)

# 8. Format retrieved documents
def format_docs(docs):
    return "\n\n".join(
        doc.page_content for doc in docs
    )

# 9. Build RAG chain
rag_chain = (
    {
        "context": retriever | format_docs,
        "question": RunnablePassthrough()
    }
    | prompt
    | llm
    | StrOutputParser()
)

# 10. Ask questions
# def ask(question: str) -> str:
#     return rag_chain.invoke(question)


# if __name__ == "__main__":
#     print("\nHealthcare RAG Chatbot Ready!")
#     print("Type 'exit' to quit.\n")

#     while True:
#         question = input("You: ")

#         if question.lower() == "exit":
#             break

#         answer = ask(question)
#         print("\nBot:", answer, "\n")
@observe()
def ask(question: str) -> str:
    handler = CallbackHandler()    # sends the LangChain steps to this trace
    return rag_chain.invoke(question, config={"callbacks": [handler]})

if __name__ == "__main__":
    for q in [
        "How can I contact my doctor?",
        "Does the hospital accept health insurance?"
    ]:
        print("Q:", q)
        print("A:", ask(q))
        print("-" * 60)

    langfuse.flush()               # send everything before the script ends