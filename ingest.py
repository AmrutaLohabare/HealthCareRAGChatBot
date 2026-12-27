
from dotenv import load_dotenv
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

# Load FAQ document
base_dir = Path(__file__).resolve().parent
file_path = base_dir / "companyFAQ.txt"
text = file_path.read_text(encoding="utf-8")

docs = [Document(page_content=text)]

# Split documents into chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=300,
    chunk_overlap=50
)

chunks = text_splitter.split_documents(docs)

# Generate embeddings and store in ChromaDB
vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=OpenAIEmbeddings(
        model="text-embedding-3-small"
    ),
    persist_directory=str(base_dir / "chroma_db")
)

print(f"Successfully ingested {len(chunks)} chunks!")
print("ChromaDB created successfully.")
