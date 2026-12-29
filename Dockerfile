FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends texlive-xetex texlive-latex-recommended texlive-latex-extra texlive-pictures texlive-fonts-recommended lmodern fontconfig libgomp1 ca-certificates curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install --no-cache-dir 'fastapi>=0.115,<1' 'uvicorn>=0.30,<1' 'pydantic>=2.9,<3'
RUN pip install --no-cache-dir numpy==2.2.6 tokenizers==0.21.4 onnxruntime==1.22.1
ARG BASE=https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3
RUN curl -fsSL --retry 3 "$BASE/tokenizer.json" -o tok && \
    curl -fsSL --retry 3 "$BASE/onnx/model.onnx" -o model.onnx && \
    echo 'ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665  model.onnx' | sha256sum -c - && \
    echo '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39  tok' | sha256sum -c -
RUN mkdir /cache && chown 10001:10001 /cache
ENV CACHE=/cache/cache.db THREADS=2 TOKENIZERS_PARALLELISM=false
COPY integrated.py retrieval.py ./
COPY app.py layout.tex ./
COPY source/ ./source/
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["uvicorn","integrated:app","--host","0.0.0.0","--port","8090","--no-access-log"]
