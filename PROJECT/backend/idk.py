from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import fitz  # PyMuPDF
from docx import Document
from PIL import Image

import io

app = FastAPI(title="NoteSpark AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_FILE_SIZE = 20 * 1024 * 1024 

@app.get("/")
def home():
    return {"message": "Welcome to the NoteSpark AI Backend!"}

@app.post("/process-document/")
