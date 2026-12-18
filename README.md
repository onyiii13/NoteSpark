# NoteSpark – AI-Based Animated Learning System

NoteSpark is an AI-powered learning application designed to help Electronic and Computer Engineering students understand complex concepts through narrated animated explainer videos.

Students can upload or scan their lecture notes in PDF, DOCX, JPG or PNG formats. The system extracts the content, identifies individual concepts and generates a dedicated animated explanation for each concept. As a bonus, there is also a library of already existing animated videos.

## How It Works

1. **Document Processing:** Extracts text from uploaded documents using PyMuPDF, python-docx and Tesseract OCR.
2. **Concept Identification:** Uses language models to identify and segment learning concepts.
3. **Video Retrieval:** Searches an existing video library using TF-IDF and cosine similarity, reusing relevant explanations where available.
4. **AI Script Generation:** Generates structured video scripts using language models when no suitable video exists. Pydantic validates the generated JSON.
5. **Narration and Rendering:** Kokoro Text-to-Speech generates narration, while Remotion renders animated videos using React and TypeScript components.

## Key Features

- Supports PDF, DOCX, JPG and PNG uploads.
- Generates narrated, concept-specific animated explanations.
- Reuses existing videos to reduce unnecessary generation.
- Creates clear, code-rendered diagrams and on-screen text.
- Synchronizes visual elements with narration timestamps.
- Stores newly generated videos for future retrieval.

## Tech Stack

| Component | Technologies |
|---|---|
| Frontend | HTML, Tailwind CSS, JavaScript, Firebase Authentication |
| Backend | Python, FastAPI, REST APIs |
| Document Processing | PyMuPDF, python-docx, Tesseract OCR |
| Retrieval | Scikit-learn, TF-IDF, Cosine Similarity |
| AI Integration | Claude Haiku 5.5, Claude, Gemini |
| Validation | Pydantic |
| Text-to-Speech | Kokoro |
| Video Rendering | Remotion, React, TypeScript, Node.js |

## Collaboration

Developed collaboratively as an AI-based educational technology project, combining software engineering, document processing, language models and automated video generation to make complex engineering concepts easier to understand.
