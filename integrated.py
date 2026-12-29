"""Add local retrieval to the existing renderer without modifying its routes."""
from threading import Lock
from fastapi import HTTPException
from pydantic import BaseModel, Field
from app import app

# One inference at a time. This also serializes all access to the SQLite connection.
gate = Lock()

class Document(BaseModel):
    id: str | int
    text: str = Field(min_length=1, max_length=12000)
    kind: str = Field(default='', max_length=120)

class Query(BaseModel):
    id: str | int
    quote: str = Field(min_length=1, max_length=12000)
    searchTerms: list[str] = Field(default_factory=list, max_length=6)

class Batch(BaseModel):
    docs: list[Document] = Field(min_length=1, max_length=2000)
    queries: list[Query] = Field(max_length=200)

def engine():
    # Keep PDF rendering available even if model loading or cache access fails.
    import retrieval
    return retrieval

@app.get('/embedding/health')
def embedding_health():
    with gate:
        service = engine()
        service.db.execute('SELECT 1 FROM vectors LIMIT 1').fetchone()
        return dict(status='ok', model=service.MODEL, dimension=384)

@app.get('/embedding/stats')
def embedding_stats():
    with gate:
        service = engine()
        count = service.db.execute('SELECT COUNT(*) FROM vectors').fetchone()[0]
        return dict(model=service.MODEL, cachedVectors=count, capacity=4096)

@app.post('/rank')
def rank(batch: Batch):
    if len(batch.model_dump_json().encode()) > 4000000:
        raise HTTPException(413, 'Retrieval request too large')
    for rows in (batch.docs, batch.queries):
        if len({r.id for r in rows}) != len(rows):
            raise HTTPException(422,'Duplicate retrieval ID')
    with gate:
        return engine().rank(batch.model_dump())
