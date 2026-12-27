#Importing section
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google import genai
import time
from google.genai import types
from docx import Document
from pptx import Presentation
from pypdf import PdfReader
from openpyxl import load_workbook
import numpy as np
import hashlib


#setting up fastapi section
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# setting embedding model
EMBED_MODEL = "gemini-embedding-001"
cache = {}

#setting up the file readers for py
def load_file(upload):
    name = upload.filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(upload.file)
        text = "\n".join(page.extract_text() for page in reader.pages)
    elif name.endswith(".docx"):
        doc = Document(upload.file)
        text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
    elif name.endswith(".pptx"):
        pres = Presentation(upload.file)
        text = "\n".join(shape.text for slide in pres.slides for shape in slide.shapes if hasattr(shape, "text"))
    elif name.endswith(".xlsx"):
        wb = load_workbook(upload.file)
        text = "\n".join(str(row) for sheet in wb for row in sheet.values)
    else:
        raise HTTPException(400, "Unsupported file type")

    return name, text

#setting up chunk size and overlap
def split_text(text, size = 1000, overlap = 80):
    chunks =[]
    start = 0
    while start < len(text):
        chunks.append(text[start:start+size])
        start += size - overlap
    return chunks

#building chunks
def build_chunks(upload):
    name, text = load_file(upload)
    return [{"source": name, "text": p} for p in split_text(text) if p.strip()]

#embedding
def embed(client, text,task):
    vector = []
    step = 90
    for i in range(0, len(text), step):
        batch = text[i:i+step]
        while True:
            try:
                result = client.models.embed_content(
                    model=EMBED_MODEL,
                    contents=batch,
                    config=types.EmbedContentConfig(task_type=task),
                )
                break
            except Exception as e:
                if "429" in str(e):
                    print("Rate limit exceeded. Retrying in 30 seconds...")
                    time.sleep(30)
                else:
                    raise
        vector.extend(e.values for e in result.embeddings)
        if i + step < len(text):
            print(f"Embedded {i+step}/{len(text)} chunks, waiting 30s...")
            time.sleep(30)
    return np.array(vector)

#searching the files
def search(client, question, chunks, vectors, k=4):
    q = embed(client, [question], "RETRIEVAL_QUERY")[0]
    q = q / np.linalg.norm(q)
    scores = vectors @ q
    top = np.argsort(scores)[::-1][:k]
    return [chunks[i] for i in top]

#directing the chatbot
@app.post("/query")
def chat(question: str = Form(...), api_key: str = Form(...), file: UploadFile = File(...)):
    client = genai.Client(api_key=api_key)
    key = hashlib.sha256(file.file.read()).hexdigest()
    file.file.seek(0)

    if key not in cache:
        chunks = build_chunks(file)
        if not chunks:
            raise HTTPException(400, "No text found in the file.")
        vectors = embed(client, [c["text"] for c in chunks], "RETRIEVAL_DOCUMENT")
        vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        cache[key] = (chunks, vectors)

    chunks, vectors = cache[key]
    found_chunks = search(client, question, chunks, vectors)    
    context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in found_chunks)

    prompt = f"""You are DOCUANT, a friendly document assistant.
Use the context below as your main source.
If it doesn't fully answer the question, you may use your general knowledge,
but clearly say which part is not from the document.
Reply to greetings naturally.
Keep answers clear and simple.

    CONTEXT:
    {context}

QUESTION: {question}"""

    response = client.models.generate_content(
        model = "gemini-3.5-flash-lite",
        contents = prompt,
    )

    return {
        "answer": response.text,
        "sources": sorted({c["source"] for c in found_chunks}),
    }