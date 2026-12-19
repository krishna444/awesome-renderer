FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends texlive-xetex texlive-latex-recommended texlive-latex-extra texlive-pictures texlive-fonts-recommended lmodern fontconfig && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install --no-cache-dir 'fastapi>=0.115,<1' 'uvicorn>=0.30,<1' 'pydantic>=2.9,<3'
COPY app.py layout.tex ./
COPY source/ ./source/
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8090","--no-access-log"]
