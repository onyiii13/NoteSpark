from fastapi import Depends, FastAPI, UploadFile, File, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

import pymupdf as fitz
from docx import Document
from PIL import Image
from urllib.parse import unquote
import hashlib
import io
import os
import re
from urllib.parse import urlsplit

import pytesseract
import subprocess

from pathlib import Path
import tempfile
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
from video_retrieval import search_videos
from video_library import (
    find_video,
    get_public_video_url,
    get_signed_video_url,
    load_library,
    remove_generated_video,
    register_generated_video,
    register_saved_generated_video,
)
from firebase_auth import require_firebase_user
from cloud_services import (
    catalog_enabled,
    catalog_configured,
    cloud_media_enabled,
    download_media_file,
    r2_configured,
    r2_bucket_name,
    r2_enabled,
)

BASE_DIR = Path(__file__).resolve().parent
GENERATED_VIDEO_DIR = Path(__file__).resolve().parent / "generated_videos"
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
FRONTEND_VIDEO_DIR = BASE_DIR.parent / "frontend" / "videos"

if (
    r2_configured() != r2_enabled()
    or catalog_configured() != catalog_enabled()
    or r2_enabled() != catalog_enabled()
):
    raise RuntimeError(
        "Configure both Cloudflare R2 and Supabase, or leave both unconfigured for local development."
    )

if os.getenv("NOTESPARK_ENV") == "production" and not cloud_media_enabled():
    raise RuntimeError(
        "Production requires Cloudflare R2 and Supabase configuration."
    )

if not cloud_media_enabled():
    app.mount(
        "/videos",
        StaticFiles(directory=str(VIDEO_DIR)),
        name="videos"
    )
    app.mount(
        "/library-videos",
        StaticFiles(directory=str(FRONTEND_VIDEO_DIR)),
        name="library-videos"
    )

FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://127.0.0.1:8765,http://localhost:8765",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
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
    file: UploadFile = File(...),
    current_user: dict = Depends(require_firebase_user),
):
    return await _process_document(file)


async def _process_document(file: UploadFile):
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

        document = Document(io.BytesIO(file_data))

        units = []

        for paragraph in document.paragraphs:

            text = paragraph.text.strip()

            if not text:
                continue

            # Normalize line endings.
            text = text.replace("\r\n", "\n").replace("\r", "\n")

            # Split only on blank-line boundaries.
            # Do not split every line, since equations and
            # explanations may belong together.
            blocks = re.split(r"\n\s*\n+", text)

            for block in blocks:

                block = block.strip()

                if not block:
                    continue

                units.append({
                    "unit_number": len(units) + 1,
                    "unit_type": "paragraph",
                    "text": block,
                    "extraction_method": "docx_text"
                })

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
async def segment_document(
    document_data: dict = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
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
async def plan_animations(
    segmentation_data: dict = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
    try:
        return create_animation_plans(segmentation_data)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Animation planning failed: {str(error)}"
        )
@app.post("/render-animation")
def render_animation_endpoint(
    plan: dict = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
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
def ai_plan_animation(
    concept: dict = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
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
def generate_concept_video(
    concept: dict = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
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
def generate_animation_scenes_endpoint(
    concept: dict = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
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
def generate_remotion_video_endpoint(
    concept: dict = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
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

# --------------------------------------------------
# Stage 5G: document -> concepts -> narrated videos
# --------------------------------------------------

@app.get("/generated-videos")
def list_generated_videos(
    current_user: dict = Depends(require_firebase_user),
):
    """List generated videos that are present in the shared library."""
    try:
        videos = []

        for item in load_library():
            if (
                item.get("source") != "generated"
                or item.get("owner_uid") != current_user.get("uid")
            ):
                continue

            video_url = get_public_video_url(item)

            if not video_url:
                continue

            videos.append({
                **{
                    key: value
                    for key, value in item.items()
                    if key not in {"src", "storage_path", "owner_uid"}
                },
                "video_url": f"/video-playback/{item['id']}",
            })

        return {
            "status": "success",
            "video_count": len(videos),
            "videos": videos,
        }

    except Exception as exc:
        print("Failed to list generated videos:", repr(exc), flush=True)

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve generated videos."
        ) from exc


@app.get("/video-catalog")
def list_video_catalog(
    current_user: dict = Depends(require_firebase_user),
):
    """Return the shared course-video metadata catalog."""
    try:
        videos = []
        for item in load_library():
            if item.get("source") != "predefined":
                continue
            video_url = get_public_video_url(item)
            if not video_url:
                continue
            thumbnail = item.get("thumbnail")
            thumbnail_url = thumbnail if isinstance(thumbnail, str) and thumbnail else None
            videos.append({
                **{
                    key: value
                    for key, value in item.items()
                    if key not in {"src", "storage_path", "owner_uid"}
                },
                "video_url": f"/video-playback/{item['id']}",
                "thumbnail_url": thumbnail_url,
            })
        return {"status": "success", "videos": videos}
    except Exception as exc:
        print("Failed to load video catalog:", repr(exc), flush=True)
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve the video catalog.",
        ) from exc


@app.get("/video-playback/{video_id}")
def get_video_playback(
    video_id: str,
    current_user: dict = Depends(require_firebase_user),
):
    video = find_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video was not found.")

    video_url = get_signed_video_url(video, current_user.get("uid"))
    if not video_url:
        raise HTTPException(status_code=404, detail="Video was not found.")
    return {"status": "success", "video_url": video_url}



@app.delete("/generated-videos/{video_id}")
def delete_generated_video(
    video_id: str,
    request: Request,
    current_user: dict = Depends(require_firebase_user),
):
    """Remove a generated video from the catalogue, retaining its MP4 file."""
    origin = request.headers.get("origin")
    if origin and origin != "null":
        if origin not in FRONTEND_ORIGINS:
            raise HTTPException(
                status_code=403,
                detail="Generated videos can only be deleted from an approved NoteSpark frontend.",
            )

    try:
        if not remove_generated_video(video_id, current_user.get("uid")):
            raise HTTPException(
                status_code=404,
                detail="Generated video was not found.",
            )
        return {"status": "success", "deleted_id": video_id}
    except OSError as error:
        print("Generated video library delete failed:", repr(error), flush=True)
        raise HTTPException(
            status_code=500,
            detail="Generated video could not be removed from the library.",
        ) from error


@app.post("/register-generated-videos")
async def register_saved_generated_videos(
    videos: list[dict] = Body(...),
    current_user: dict = Depends(require_firebase_user),
):
    """Import browser-saved generated videos into the shared search library."""
    for item in videos:
        try:
            register_saved_generated_video(item, current_user.get("uid"))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except OSError as exc:
            print("Saved video library sync failed:", repr(exc), flush=True)
            raise HTTPException(
                status_code=500,
                detail="A saved video could not be added to the library.",
            ) from exc

    return {"status": "success", "registered_count": len(videos)}


# @app.post("/generate-animation-video")


import subprocess
import tempfile
import uuid
from pathlib import Path


def combine_video_files(video_paths, output_dir):
    """Normalize and combine chapter videos into one MP4."""

    if not video_paths:
        raise ValueError("No video files were supplied.")

    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"notespark_lesson_{uuid.uuid4().hex}.mp4"

    with tempfile.TemporaryDirectory(prefix="notespark_merge_") as temp:
        temp_dir = Path(temp)
        normalized = []

        for index, original in enumerate(video_paths):
            original = Path(original).resolve()
            if not original.is_file():
                raise FileNotFoundError(str(original))

            normalized_path = temp_dir / f"chapter_{index:03d}.mp4"

            # Normalize video and audio for reliable concatenation.
            command = [
                "ffmpeg", "-y",
                "-i", str(original),
                "-f", "lavfi",
                "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-map", "0:v:0",
                "-map", "0:a:0?",
                "-map", "1:a:0",
                "-vf",
                "scale=1280:720:force_original_aspect_ratio=decrease,"
                "pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
                "setsar=1,fps=30,format=yuv420p",
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "22",
                "-c:a", "aac",
                "-ar", "48000",
                "-ac", "2",
                "-shortest",
                str(normalized_path),
            ]

            # Use the original audio when present. Otherwise,
            # substitute silence rather than mixing two tracks.
            probe = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-select_streams", "a:0",
                    "-show_entries", "stream=index",
                    "-of", "csv=p=0",
                    str(original),
                ],
                capture_output=True,
                text=True,
                check=True,
            )

            has_audio = bool(probe.stdout.strip())

            if has_audio:
                command = [
                    "ffmpeg", "-y",
                    "-i", str(original),
                    "-map", "0:v:0",
                    "-map", "0:a:0",
                    "-vf",
                    "scale=1280:720:force_original_aspect_ratio=decrease,"
                    "pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
                    "setsar=1,fps=30,format=yuv420p",
                    "-c:v", "libx264",
                    "-preset", "veryfast",
                    "-crf", "22",
                    "-c:a", "aac",
                    "-ar", "48000",
                    "-ac", "2",
                    str(normalized_path),
                ]

            subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
            )
            normalized.append(normalized_path)

        concat_file = temp_dir / "chapters.txt"
        concat_file.write_text(
            "\n".join(
                f"file '{path.as_posix()}'"
                for path in normalized
            ),
            encoding="utf-8",
        )

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_file),
                "-c", "copy",
                "-movflags", "+faststart",
                str(output_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

    return output_path


def resolve_video_path(video_url):
    """Convert a backend-served video URL to a safe local file path."""

    if not isinstance(video_url, str):
        raise ValueError("Invalid video URL.")

    if video_url.startswith("r2://"):
        bucket_and_object = video_url[5:].split("/", 1)
        if (
            len(bucket_and_object) != 2
            or bucket_and_object[0] != r2_bucket_name()
            or not bucket_and_object[1]
        ):
            raise ValueError("Invalid R2 video path.")
        object_name = bucket_and_object[1]
        cache_key = hashlib.sha256(object_name.encode("utf-8")).hexdigest()
        cached_path = (
            Path(tempfile.gettempdir())
            / "notespark-video-cache"
            / f"{cache_key}.mp4"
        )
        if not cached_path.is_file():
            return download_media_file(object_name, cached_path)
        return cached_path

    if video_url.startswith("/library-videos/"):
        root = FRONTEND_VIDEO_DIR.resolve()
        relative = unquote(
            video_url.removeprefix("/library-videos/")
        )

    elif video_url.startswith("/videos/"):
        root = GENERATED_VIDEO_DIR.resolve()
        relative = unquote(
            video_url.removeprefix("/videos/")
        )

    else:
        raise ValueError(f"Unsupported video URL: {video_url}")

    path = (root / relative).resolve()

    try:
        path.relative_to(root)
    except ValueError:
        raise ValueError("Video path is outside the allowed directory.")

    if not path.is_file():
        raise FileNotFoundError(f"Video file not found: {path}")

    return path

@app.post("/generate-document-video")
async def generate_document_video(
    file: UploadFile = File(...),
    max_concepts: int = 20,
    current_user: dict = Depends(require_firebase_user),
):
    """Upload a document and render one narrated MP4 per selected concept.

    Each concept may trigger a Claude request and video render.
    """
    if not 1 <= max_concepts <= 20:
        raise HTTPException(status_code=422, detail="max_concepts must be between 1 and 20.")

    # Reuse the tested upload/extraction implementation and response schema.
    document_data = await _process_document(file)
    if not document_data.get("content", {}).get("text", "").strip():
        raise HTTPException(status_code=422, detail="No readable text was found in the document.")

    try:
        segmentation = extract_concepts_with_gemini(document_data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        print("Document segmentation failed:", repr(exc), flush=True)
        raise HTTPException(status_code=502, detail="Concept segmentation failed.") from exc

    concepts = segmentation.get("concepts") if isinstance(segmentation, dict) else None
    if not isinstance(concepts, list) or not concepts:
        raise HTTPException(status_code=422, detail="No concepts were returned by segmentation.")

    videos = []
    video_paths = []
    generated_video_count = 0
    matched_video_ids = set()
    for concept in concepts[:max_concepts]:
        if not isinstance(concept, dict):
            raise HTTPException(status_code=502, detail="Segmentation returned an invalid concept.")

        query = "\n".join(
            value.strip()
            for value in (concept.get("title"), concept.get("explanation"))
            if isinstance(value, str) and value.strip()
        )

        # Search for a relevant, previously generated lesson.
        matches = search_videos(
            query,
            top_k=3,
            user_uid=current_user.get("uid"),
        )

        selected_match = None
        minimum_similarity = 0.35  # Initial threshold; tune after testing.

        for match in matches:
            video_id = match.get("id")
            similarity = match.get("similarity", 0)

            if (
                video_id in matched_video_ids
                or not isinstance(similarity, (int, float))
                or similarity < minimum_similarity
            ):
                continue

            video_url = get_public_video_url(match)

            if not video_url:
                continue

            selected_match = {
                "concept_id": concept.get("concept_id"),
                "concept_title": concept.get("title"),
                "scene_title": match.get("title"),
                "source": "library",
                "video_id": video_id,
                "similarity": similarity,
                "description": match.get("description", ""),
                "search_details": match.get("search_details", ""),
                "video": {
                    "video_url": video_url,
                    "duration_seconds": match.get("duration_seconds", 0),
                    "scene_count": match.get("scene_count", 0),
                },
            }

            break

        if selected_match is not None:
            videos.append(selected_match)

            video_paths.append(
                resolve_video_path(
                    selected_match["video"]["video_url"]
                )
            )

            matched_video_ids.add(
                selected_match["video_id"]
            )

            continue


        try:
            scene_plan = generate_animation_scenes(concept)
            video = render_remotion_video(scene_plan)
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Could not generate concept {concept.get('concept_id', 'unknown')}: {exc}",
            ) from exc
        except AnthropicError as exc:
            print("Claude error:", repr(exc), flush=True)
            raise HTTPException(status_code=502, detail="Claude scene planning failed.") from exc
        except RuntimeError as exc:
            print("Video rendering error:", repr(exc), flush=True)
            raise HTTPException(status_code=500, detail="Video rendering failed.") from exc

        try:
            register_generated_video(
                video,
                concept,
                scene_plan["title"],
                owner_uid=current_user.get("uid"),
            )
        except (OSError, ValueError) as exc:
            print("Generated video library update failed:", repr(exc), flush=True)
            raise HTTPException(
                status_code=500,
                detail="The video was generated but could not be added to the library.",
            ) from exc

        
        videos.append({
            "concept_id": concept.get("concept_id"),
            "concept_title": concept.get("title"),
            "scene_title": scene_plan["title"],
            "source": "generated",
            "video": video,
        })

        # Include this generated clip in the final video.
        video_paths.append(
            resolve_video_path(video["video_url"])
        )
        matched_video_ids.add(
            f"generated-{video['filename']}"
        )
        generated_video_count += 1

    # The for loop has finished.
    # Combine ALL selected clips into ONE video.
    if not video_paths:
        raise HTTPException(
            status_code=422,
            detail="No videos were selected for the final lesson."
        )
    # Remove repeated video files while preserving chapter order.
    video_paths = list(dict.fromkeys(video_paths))
    print("VIDEOS TO COMBINE:", video_paths, flush=True)

    try:
        final_path = combine_video_files(
            video_paths,
            GENERATED_VIDEO_DIR
        )

    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print("Final video composition failed:", repr(exc), flush=True)

        if isinstance(exc, subprocess.CalledProcessError):
            print("FFmpeg STDERR:", exc.stderr, flush=True)

        raise HTTPException(
            status_code=500,
            detail="Could not combine the lesson videos."
        ) from exc

    final_video = {
        "filename": final_path.name,
        "video_url": f"/video-playback/generated-{final_path.name}",
    }
    try:
        final_entry = register_generated_video(
            {
                **final_video,
                "duration_seconds": sum(
                    float(chapter["video"].get("duration_seconds", 0))
                    for chapter in videos
                ),
                "scene_count": sum(
                    int(chapter["video"].get("scene_count", 0))
                    for chapter in videos
                ),
            },
            {
                "title": document_data.get("document", {}).get(
                    "filename", "Generated lesson"
                ),
                "explanation": "Combined lesson generated from uploaded material.",
            },
            document_data.get("document", {}).get(
                "filename", "Generated lesson"
            ),
            owner_uid=current_user.get("uid"),
        )
        final_video["video_url"] = f"/video-playback/{final_entry['id']}"
    except (OSError, ValueError) as exc:
        print("Final generated video registration failed:", repr(exc), flush=True)
        raise HTTPException(
            status_code=500,
            detail="The lesson was rendered but could not be saved to video storage.",
        ) from exc

    return {
        "status": "success",
        "document": segmentation.get(
            "document",
            document_data.get("document")
        ),
        "concept_count": len(concepts),
        "included_concept_count": min(len(concepts), max_concepts),
        "video_count": 1,
        "generated_video_count": generated_video_count,
        "reused_video_count": len(videos) - generated_video_count,
        "video": final_video,
        "chapters": videos,
    }
@app.post("/render-scene-plan")
async def render_scene_plan(
    payload: dict,
    current_user: dict = Depends(require_firebase_user),
):
    """
    Render an existing animation scene plan into a video.

    Accepts either:
    1. A scene plan directly.
    2. A response containing a "scene_data" property.
    """

    scene_plan = payload.get("scene_data", payload)

    if not isinstance(scene_plan, dict):
        raise HTTPException(
            status_code=422,
            detail="Scene plan must be a JSON object."
        )

    if not isinstance(scene_plan.get("scenes"), list) or not scene_plan["scenes"]:
        raise HTTPException(
            status_code=422,
            detail="Scene plan must contain a non-empty scenes list."
        )

    try:
        video = render_remotion_video(scene_plan)

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    except RuntimeError as exc:
        print("Scene rendering failed:", repr(exc), flush=True)

        raise HTTPException(
            status_code=500,
            detail="Video rendering failed."
        ) from exc

    return {
        "status": "success",
        "scene_title": scene_plan.get("title"),
        "scene_count": len(scene_plan["scenes"]),
        "video": video
    }
@app.post("/test-animations")
def test_animations(
    current_user: dict = Depends(require_firebase_user),
):
    scene_plan = {
        "title": "NoteSpark Animation Test",
        "fps": 30,
        "scenes": [
            {
                "id": "animation_test",
                "duration": 6,
                "background": "#101827",
                "narration": (
                    "This scene demonstrates highlighting "
                    "and pulsing animations."
                ),
                "elements": [
                    {
                        "type": "text",
                        "content": "Animation Test",
                        "x": 10,
                        "y": 8,
                        "width": 80,
                        "fontSize": 54,
                        "color": "#ffffff",
                        "animation": "fade_in",
                    },
                    {
                        "type": "circle",
                        "x": 20,
                        "y": 38,
                        "width": 15,
                        "color": "#38bdf8",
                        "animation": "pulse",
                        "delay": 1,
                    },
                    {
                        "type": "rectangle",
                        "x": 55,
                        "y": 38,
                        "width": 22,
                        "height": 20,
                        "color": "#f59e0b",
                        "animation": "highlight",
                        "delay": 2,
                    },
                    {
                        "type": "svg",
                        "x": 12,
                        "y": 60,
                        "width": 70,
                        "height": 28,
                        "viewBox": "0 0 500 150",
                        "lines": [
                            {
                                "x1": 40,
                                "y1": 75,
                                "x2": 460,
                                "y2": 75,
                                "stroke": "#64748b",
                                "strokeWidth": 4
                            }
                        ],
                        "animation": "flow",
                        "delay": 1,
                        "color": "#38bdf8",
                        "flowPoints": [
                            {"x": 40, "y": 75},
                            {"x": 460, "y": 75}
                        ],
                        "flowDuration": 2,
                        "flowRadius": 9
                    },
                    {
                        "type": "svg",
                        "x": 20,
                        "y": 35,
                        "width": 60,
                        "height": 30,
                        "viewBox": "0 0 500 200",
                        "arrows": [
                            {
                                "x1": 400,
                                "y1": 100,
                                "x2": 100,
                                "y2": 100,
                                "stroke": "#facc15",
                                "strokeWidth": 5,
                                "headSize": 18
                            }
                        ],
                        "animation": "fade_in"
                    }
                ],
            }
        ],
    }

    try:
        video = render_remotion_video(scene_plan)

        return {
            "status": "success",
            "video": video,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc