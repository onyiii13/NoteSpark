FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:${PATH}" \
    KOKORO_PYTHON=/opt/venv/bin/python \
    NOTESPARK_REMOTION_DIR=/app/notespark-renderer \
    PORT=8080

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    dvisvgm \
    ffmpeg \
    ghostscript \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libcups2 \
    libcairo2-dev \
    libdbus-1-3 \
    libdrm2 \
    libexpat1 \
    libfontconfig1 \
    libgbm1 \
    libgomp1 \
    libglib2.0-0 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libpango1.0-dev \
    libx11-6 \
    libx11-xcb1 \
    libxcb1 \
    libxcomposite1 \
    libxcursor1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxi6 \
    libxrandr2 \
    libxrender1 \
    libxss1 \
    libxtst6 \
    pkg-config \
    python3 \
    python3-dev \
    python3-pip \
    python3-venv \
    espeak-ng \
    tesseract-ocr \
    texlive-fonts-recommended \
    texlive-latex-extra \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/venv
COPY backend/requirements.txt /app/backend/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/venv/bin/pip install --no-cache-dir \
        --index-url https://download.pytorch.org/whl/cpu \
        --extra-index-url https://pypi.org/simple torch \
    && /opt/venv/bin/pip install --no-cache-dir -r /app/backend/requirements.txt

WORKDIR /app/notespark-renderer
COPY notespark-renderer/package.json notespark-renderer/package-lock.json ./
RUN npm ci --omit=dev
COPY notespark-renderer/ ./

RUN useradd --uid 10001 --create-home app \
    && mkdir -p /app/backend/generated_videos /app/frontend/videos \
    && chown -R app:app /app /home/app
USER app
RUN npx remotion browser ensure
USER root
RUN /opt/venv/bin/python -m spacy download en_core_web_sm \
    && /opt/venv/bin/python -c "import spacy; spacy.load('en_core_web_sm')"
USER app

WORKDIR /app
COPY --chown=app:app backend/ /app/backend/
COPY --chown=app:app frontend/videos.js /app/frontend/videos.js
WORKDIR /app/backend

EXPOSE 8080
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
