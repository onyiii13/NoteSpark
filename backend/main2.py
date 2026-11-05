from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import pymupdf as fitz
from docx import Document
from PIL import Image

import io
import re

import pytesseract

from pathlib import Path
import uuid

from pathlib import Path
from fastapi.staticfiles import StaticFiles

from animation_renderer import render_animation

from concept_segmentation import segment_concepts

from gemini_concepts import extract_concepts_with_gemini

from animation_planner import create_animation_plans

from gemini_animation_planner import create_gemini_animation_plan
from claude_animation_planner import generate_animation_scenes
from anthropic import AnthropicError
from remotion_video_renderer import render_remotion_video

BASE_DIR = Path(__file__).resolve().parent

IMAGE_OUTPUT_DIR = BASE_DIR / "extracted_images"
IMAGE_OUTPUT_DIR.mkdir(exist_ok=True)

def clean_text(text):
    text = re.sub(r"\s+", " ", text)
    return text.strip()
def clean_structured_text(text):
    # Normalize Windows and old-style line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove extra spaces within each line
    lines = [
        re.sub(r"[ \t]+", " ", line).strip()
        for line in text.split("\n")
    ]

    # Keep paragraph boundaries, but remove excessive blank lines
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()
# sample_text = """
# GSM Network Architecture


# The network consists of four subsystems.

# Mobile Station (MS)

# The mobile station contains the mobile equipment and SIM.
# """

# print(clean_structured_text(sample_text))
def standardize_content(
    filename,
    file_type,
    units,
    images=None,
    warnings=None
):
    # Combine all non-empty text into one AI-ready input.
    full_text = "\n\n".join(
        unit["text"]
        for unit in units
        if unit.get("text", "").strip()
    )

    return {
        "status": "success",
        "schema_version": "1.0",
        "document": {
            "filename": filename,
            "file_type": file_type,
            "unit_count": len(units)
        },
        "content": {
            "text": full_text,
            "units": units
        },
        "images": images or [],
        "warnings": warnings or []
    }

app = FastAPI(title="NoteSpark Backend")

VIDEO_DIR = Path(__file__).resolve().parent / "generated_videos"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/videos",
    StaticFiles(directory=str(VIDEO_DIR)),
    name="videos"
)

# --------------------------------------------------
# Allow the NoteSpark frontend to communicate
# with the backend
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,

    allow_origins=["*"],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"],
)


# --------------------------------------------------
# File size limit
# --------------------------------------------------

MAX_FILE_SIZE = 20 * 1024 * 1024


# --------------------------------------------------
# Test endpoint
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "NoteSpark backend is running"
    }


# --------------------------------------------------
# Document processing endpoint
# --------------------------------------------------

@app.post("/process-document")
async def process_document(
    file: UploadFile = File(...)
):

    # ----------------------------------------------
    # Read the uploaded file
    # ----------------------------------------------

    file_data = await file.read()


    # ----------------------------------------------
    # Check file size
    # ----------------------------------------------

    if len(file_data) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="File is larger than 20 MB."
        )


    filename = file.filename or ""
    content_type = file.content_type or ""


    # ----------------------------------------------
    # PDF PROCESSING
    # ----------------------------------------------
    if content_type == "application/pdf":
        pdf = fitz.open(stream=file_data, filetype="pdf")
        upload_id = uuid.uuid4().hex[:12]
        pages = []
        for page_number, page in enumerate(pdf):
            text = clean_structured_text(page.get_text())
            page_source = "pdf_text"

            # If little text was extracted, try OCR.
            if len(text) < 20:
                pix = page.get_pixmap(
                    dpi=200,
                    colorspace=fitz.csRGB,
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                text = clean_text(
                    pytesseract.image_to_string(image, lang="eng")
                )

                if text:
                    page_source = "ocr"
                else:
                    page_source = "possibly_scanned"
            page_images = []

            for image_index, image_info in enumerate(
                page.get_images(full=True),
                start=1
            ):
                xref = image_info[0]

                extracted_image = pdf.extract_image(xref)

                image_bytes = extracted_image["image"]
                image_format = extracted_image["ext"]

                image_filename = (
                    f"{upload_id}_page_{page_number + 1}"
                    f"_image_{image_index}.{image_format}"
                )

                image_path = IMAGE_OUTPUT_DIR / image_filename
                image_path.write_bytes(image_bytes)

                page_images.append({
                    "filename": image_filename,
                    "format": image_format,
                    "width": extracted_image["width"],
                    "height": extracted_image["height"]
                })

            pages.append({
                "page": page_number + 1,
                "text": text,
                "source": page_source,
                "images": page_images
            })
        
        units = [
        {
            "unit_number": page["page"],
            "unit_type": "page",
            "text": page["text"],
            "extraction_method": page["source"]
        }
            for page in pages
            ]

        images = []

        for page in pages:
            for image_info in page["images"]:
                images.append({
                    **image_info,
                    "page_number": page["page"],
                    "relative_path": (
                        f"extracted_images/{image_info['filename']}"
                    ),
                    "source": "embedded_pdf_image"
            })

        return standardize_content(
            filename=filename,
            file_type="pdf",
            units=units,
            images=images,
            warnings=[]
        )




    # ----------------------------------------------
    # DOCX PROCESSING
    # ----------------------------------------------

    elif (
        content_type
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):

        document = Document(
            io.BytesIO(file_data)
        )


        paragraphs = []


        for paragraph in document.paragraphs:

            if paragraph.text.strip():

                paragraphs.append(
                    paragraph.text
                )


        units = [
            {
                "unit_number": index,
                "unit_type": "paragraph",
                "text": paragraph,
                "extraction_method": "docx_text"
            }
            for index, paragraph in enumerate(paragraphs, start=1)
        ]

        return standardize_content(
            filename=filename,
            file_type="docx",
            units=units,
            images=[],
            warnings=[]
        )

    # ----------------------------------------------
    # IMAGE PROCESSING
    # ----------------------------------------------
    elif content_type.startswith("image/"):
        try:
            image = Image.open(io.BytesIO(file_data))
            image.load()

            extracted_text = pytesseract.image_to_string(
                image,
                lang="eng"
            )

            extracted_text = clean_text(extracted_text)

            units = [
                {
                    "unit_number": 1,
                    "unit_type": "image",
                    "text": extracted_text,
                    "extraction_method": "ocr"
                }
            ]

            return standardize_content(
                filename=filename,
                file_type="image",
                units=units,
                images=[],
                warnings=(
                    [] if extracted_text
                    else ["No readable text was detected in the image."]
                )
            )

        except Exception as error:
            raise HTTPException(
                status_code=400,
                detail=f"Image processing failed: {error}"
            )
    

    # ----------------------------------------------
    # UNSUPPORTED FILE
    # ----------------------------------------------

    else:

        raise HTTPException(

            status_code=400,

            detail=f"Unsupported file type: {content_type}"

        )

from fastapi import Body


@app.post("/segment-concepts")
async def segment_document(document_data: dict = Body(...)):
    try:
        return extract_concepts_with_gemini(document_data)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print("Gemini extraction error:", error)
        raise HTTPException(
            status_code=502,
            detail="Gemini concept extraction failed."
        )
@app.post("/plan-animations")
async def plan_animations(segmentation_data: dict = Body(...)):
    try:
        return create_animation_plans(segmentation_data)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Animation planning failed: {str(error)}"
        )
@app.post("/render-animation")
def render_animation_endpoint(plan: dict = Body(...)):
    try:
        return render_animation(plan)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        print("Rendering error:", error)
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

@app.post("/ai-plan-animation")
def ai_plan_animation(concept: dict = Body(...)):
    try:
        plan = create_gemini_animation_plan(concept)

        return {
            "status": "success",
            "animation_plan": plan
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Animation planning failed: {error}"
        )

@app.post("/generate-concept-video")
def generate_concept_video(concept: dict = Body(...)):
    """
    Convert an extracted engineering concept directly
    into a narrated animation video.
    """

    try:
        # Step 1: Gemini creates the animation instructions
        plan = create_gemini_animation_plan(concept)

        # Step 2: Ensure the selected template can be rendered
        
        # Step 3: Manim renders the video and Piper adds narration
        result = render_animation(plan)

        return {
            "status": "success",
            "concept_id": plan["concept_id"],
            "subject": plan["subject"],
            "title": plan["title"],
            "animation_plan": plan,
            "video": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Video generation failed: {error}"
        )


# --------------------------------------------------
# Claude -> Remotion scene planning (does not render)
# --------------------------------------------------
@app.post("/generate-animation-scenes")
def generate_animation_scenes_endpoint(concept: dict = Body(...)):
    try:
        plan = generate_animation_scenes(concept)
        return {"status": "success", "scene_data": plan}
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except AnthropicError as error:
        print("Claude API error:", type(error).__name__)
        raise HTTPException(status_code=502, detail="Claude animation planning service unavailable.")
    except RuntimeError as error:
        print("Claude configuration error:", str(error))
        raise HTTPException(status_code=500, detail="Claude animation planner is not configured.")


# --------------------------------------------------
# Claude -> validated scene plan -> Remotion MP4
# --------------------------------------------------
@app.post("/generate-remotion-video")
def generate_remotion_video_endpoint(concept: dict = Body(...)):
    try:
        plan = generate_animation_scenes(concept)
        result = render_remotion_video(plan)
        return {
            "status": "success",
            "title": plan["title"],
            "scene_data": plan,
            "video": result,
        }
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except AnthropicError as error:
        print("Claude API error:", type(error).__name__)
        raise HTTPException(
            status_code=502,
            detail="Claude animation planning service unavailable.",
        )
    except RuntimeError as error:
        print("Remotion generation error:", str(error))
        raise HTTPException(status_code=500, detail=str(error))
