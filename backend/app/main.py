from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

from .db import Base, engine, get_db
from .models import Book, Rating, Tag, BookTag
from .schemas import BookOut, RatingIn

app = FastAPI(title="BookRec API")

# Tabloları oluştur
Base.metadata.create_all(bind=engine)


# -----------------------
# Health
# -----------------------
@app.get("/health")
def health():
    return {"status": "ok"}


# -----------------------
# Books
# -----------------------
@app.get("/books", response_model=list[BookOut])
def list_books(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    offset = (page - 1) * page_size
    stmt = select(Book).order_by(Book.book_id).offset(offset).limit(page_size)
    return db.execute(stmt).scalars().all()


# ⚠️ Search her zaman /books/{book_id} üstünde olmalı
@app.get("/books/search", response_model=list[BookOut])
def search_books(
    query: str = Query(..., min_length=2),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    offset = (page - 1) * page_size
    q = f"%{query}%"
    stmt = (
        select(Book)
        .where((Book.title.ilike(q)) | (Book.authors.ilike(q)))
        .order_by(Book.ratings_count.desc().nullslast())
        .offset(offset)
        .limit(page_size)
    )
    return db.execute(stmt).scalars().all()


@app.get("/books/{book_id}", response_model=BookOut)
def book_detail(book_id: int, db: Session = Depends(get_db)):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


# -----------------------
# Ratings
# -----------------------
@app.post("/ratings")
def add_rating(payload: RatingIn, db: Session = Depends(get_db)):
    if payload.rating < 1 or payload.rating > 5:
        raise HTTPException(status_code=400, detail="rating 1-5 arası olmalı")

    book = db.get(Book, payload.book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    r = Rating(user_id=payload.user_id, book_id=payload.book_id, rating=payload.rating)
    db.add(r)
    db.commit()
    return {"status": "ok"}


# -----------------------
# Content-based TF-IDF cache
# -----------------------
_tfidf = None
_tfidf_matrix = None
_book_ids = None


def _build_tfidf(db: Session):
    """Title + Authors + (top taglar) ile TF-IDF modeli kur."""
    global _tfidf, _tfidf_matrix, _book_ids

    books = db.execute(
        select(Book.book_id, Book.title, Book.authors).order_by(Book.book_id)
    ).all()
    _book_ids = [b[0] for b in books]

    # tag_id -> tag_name
    tag_rows = db.execute(select(Tag.tag_id, Tag.tag_name)).all()
    tag_map = {t[0]: (t[1] or "") for t in tag_rows}

    # goodreads_book_id -> [(tag_name, count), ...]
    bt_rows = db.execute(
        select(BookTag.goodreads_book_id, BookTag.tag_id, BookTag.count)
    ).all()

    book_to_tags: dict[int, list[tuple[str, int]]] = {}
    for gid, tag_id, cnt in bt_rows:
        name = tag_map.get(tag_id, "")
        if not name:
            continue
        book_to_tags.setdefault(gid, []).append((name, int(cnt or 0)))

    texts = []
    for book_id, title, authors in books:
        base = f"{title or ''} {authors or ''}".strip()

        tags = book_to_tags.get(book_id, [])
        tags_sorted = sorted(tags, key=lambda x: x[1], reverse=True)[:10]
        tag_text = " ".join([t[0].replace("-", " ").replace("_", " ") for t in tags_sorted]).strip()

        full_text = (base + " " + tag_text).strip()
        texts.append(full_text)

    _tfidf = TfidfVectorizer(stop_words="english", max_features=60000)
    _tfidf_matrix = _tfidf.fit_transform(texts)


# -----------------------
# Recommendations
# -----------------------
@app.get("/recommendations/book/{book_id}", response_model=list[BookOut])
def recommend_similar_books(
    book_id: int,
    n: int = Query(10, ge=1, le=30),
    db: Session = Depends(get_db),
):
    global _tfidf_matrix, _book_ids

    if _tfidf_matrix is None or _book_ids is None:
        _build_tfidf(db)

    if book_id not in _book_ids:
        raise HTTPException(status_code=404, detail="Book not found")

    idx = _book_ids.index(book_id)
    sims = cosine_similarity(_tfidf_matrix[idx], _tfidf_matrix).flatten()
    sims[idx] = -1  # kendisini çıkar

    top_idx = sims.argsort()[::-1][:n]
    rec_ids = [int(_book_ids[i]) for i in top_idx]

    rec_books = db.execute(select(Book).where(Book.book_id.in_(rec_ids))).scalars().all()
    rec_map = {b.book_id: b for b in rec_books}
    return [rec_map[i] for i in rec_ids if i in rec_map]


@app.get("/recommendations/user/{user_id}", response_model=list[BookOut])
def recommend_for_user(
    user_id: int,
    n: int = Query(15, ge=1, le=50),
    db: Session = Depends(get_db),
):
    global _tfidf_matrix, _book_ids

    if _tfidf_matrix is None or _book_ids is None:
        _build_tfidf(db)

    user_ratings = db.execute(
        select(Rating.book_id, Rating.rating).where(Rating.user_id == user_id)
    ).all()

    # hiç puan yoksa popüler kitaplar
    if not user_ratings:
        stmt = select(Book).order_by(Book.ratings_count.desc().nullslast()).limit(n)
        return db.execute(stmt).scalars().all()

    rated_set = set([bid for bid, _ in user_ratings])

    liked = [(bid, r) for bid, r in user_ratings if r >= 4 and bid in _book_ids]
    if not liked:
        liked = [(bid, r) for bid, r in user_ratings if bid in _book_ids]

    scores = np.zeros(len(_book_ids), dtype=float)

    for bid, r in liked:
        idx = _book_ids.index(bid)
        sims = cosine_similarity(_tfidf_matrix[idx], _tfidf_matrix).flatten()
        scores += sims * float(r)

    # kullanıcı zaten puanladıklarını çıkar
    for bid in rated_set:
        if bid in _book_ids:
            scores[_book_ids.index(bid)] = -1

    # --- Hibrit boost: popülerlik + ortalama rating ---
    alpha = 1.0
    beta = 0.15   # popülerlik etkisi
    gamma = 0.10  # ortalama rating etkisi

    meta = db.execute(select(Book.book_id, Book.ratings_count, Book.average_rating)).all()
    meta_map = {m[0]: (int(m[1] or 0), float(m[2] or 0.0)) for m in meta}

    max_count = max([v[0] for v in meta_map.values()] + [1])
    max_avg = 5.0

    for i, bid in enumerate(_book_ids):
        cnt, avg = meta_map.get(bid, (0, 0.0))
        pop_norm = cnt / max_count
        avg_norm = avg / max_avg
        scores[i] = alpha * scores[i] + beta * pop_norm + gamma * avg_norm
    # --- Hibrit boost sonu ---

    top_idx = scores.argsort()[::-1][:n]
    rec_ids = [int(_book_ids[i]) for i in top_idx if scores[i] > 0]

    if not rec_ids:
        # nadiren tüm skorlar <=0 kalabilir; fallback
        stmt = select(Book).order_by(Book.ratings_count.desc().nullslast()).limit(n)
        return db.execute(stmt).scalars().all()

    rec_books = db.execute(select(Book).where(Book.book_id.in_(rec_ids))).scalars().all()
    rec_map = {b.book_id: b for b in rec_books}
    return [rec_map[i] for i in rec_ids if i in rec_map]
