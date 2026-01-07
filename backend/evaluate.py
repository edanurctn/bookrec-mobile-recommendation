import random
import numpy as np
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.db import SessionLocal
from app.models import Book, Rating, Tag, BookTag


# -----------------------------
# Metrics
# -----------------------------
def precision_at_k(recs, relevant, k):
    recs_k = recs[:k]
    if k <= 0 or not recs_k:
        return 0.0
    hit = sum(1 for r in recs_k if r in relevant)
    return hit / float(k)

def recall_at_k(recs, relevant, k):
    recs_k = recs[:k]
    if not relevant:
        return 0.0
    hit = sum(1 for r in recs_k if r in relevant)
    return hit / float(len(relevant))

def average_precision_at_k(recs, relevant, k):
    recs_k = recs[:k]
    if not relevant:
        return 0.0
    hits = 0
    s = 0.0
    for i, r in enumerate(recs_k, start=1):
        if r in relevant:
            hits += 1
            s += hits / float(i)
    return s / float(min(len(relevant), k))

def ndcg_at_k(recs, relevant, k):
    recs_k = recs[:k]
    if not recs_k:
        return 0.0
    dcg = 0.0
    for i, r in enumerate(recs_k, start=1):
        rel = 1.0 if r in relevant else 0.0
        dcg += rel / np.log2(i + 1)

    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(i + 1) for i in range(1, ideal_hits + 1))
    return dcg / idcg if idcg > 0 else 0.0


# -----------------------------
# Build TF-IDF (title+authors+tags)
# -----------------------------
def build_tfidf(db: Session):
    books = db.execute(select(Book.book_id, Book.title, Book.authors).order_by(Book.book_id)).all()
    book_ids = [int(b[0]) for b in books]

    tag_rows = db.execute(select(Tag.tag_id, Tag.tag_name)).all()
    tag_map = {int(t[0]): (t[1] or "") for t in tag_rows}

    bt_rows = db.execute(select(BookTag.goodreads_book_id, BookTag.tag_id, BookTag.count)).all()
    book_to_tags = defaultdict(list)
    for gid, tag_id, cnt in bt_rows:
        name = tag_map.get(int(tag_id), "")
        if name:
            book_to_tags[int(gid)].append((name, int(cnt or 0)))

    texts = []
    for bid, title, authors in books:
        bid = int(bid)
        base = f"{title or ''} {authors or ''}".strip()
        tags = book_to_tags.get(bid, [])
        tags_sorted = sorted(tags, key=lambda x: x[1], reverse=True)[:10]
        tag_text = " ".join([t[0].replace("-", " ").replace("_", " ") for t in tags_sorted]).strip()
        texts.append((base + " " + tag_text).strip())

    vectorizer = TfidfVectorizer(stop_words="english", max_features=60000)
    tfidf_matrix = vectorizer.fit_transform(texts)
    return book_ids, tfidf_matrix


# -----------------------------
# Recommend: content-only or hybrid
# -----------------------------
def recommend_user(
    user_ratings_train,
    book_ids,
    tfidf_matrix,
    meta_map,
    mode="hybrid",  # "content" or "hybrid"
    n=50,
    alpha=1.0,
    beta=0.15,
    gamma=0.10,
):
    book_id_to_idx = {bid: i for i, bid in enumerate(book_ids)}
    rated_set = set(bid for bid, _ in user_ratings_train)

    liked = [(bid, r) for bid, r in user_ratings_train if r >= 4 and bid in book_id_to_idx]
    if not liked:
        liked = [(bid, r) for bid, r in user_ratings_train if bid in book_id_to_idx]

    scores = np.zeros(len(book_ids), dtype=float)

    for bid, r in liked:
        idx = book_id_to_idx[bid]
        sims = cosine_similarity(tfidf_matrix[idx], tfidf_matrix).flatten()
        scores += sims * float(r)

    # kullanıcı zaten puanladıklarını çıkar
    for bid in rated_set:
        if bid in book_id_to_idx:
            scores[book_id_to_idx[bid]] = -1

    if mode == "hybrid":
        max_count = max([v[0] for v in meta_map.values()] + [1])
        max_avg = 5.0
        for i, bid in enumerate(book_ids):
            cnt, avg = meta_map.get(bid, (0, 0.0))
            pop_norm = cnt / max_count
            avg_norm = avg / max_avg
            scores[i] = alpha * scores[i] + beta * pop_norm + gamma * avg_norm

    top_idx = scores.argsort()[::-1][:n]
    rec_ids = [int(book_ids[i]) for i in top_idx if scores[i] > 0]
    return rec_ids


def evaluate_model(db: Session, user_to_ratings, book_ids, tfidf_matrix, meta_map, users, ks, mode):
    results = {k: {"p": [], "r": [], "map": [], "ndcg": []} for k in ks}

    for u in users:
        lst = user_to_ratings[u]

        # Leave-2-out: test = 2 item, train = kalan
        test_items = random.sample(lst, k=2)
        train = [x for x in lst if x not in test_items]
        relevant = {b for b, _ in test_items}

        recs = recommend_user(
            user_ratings_train=train,
            book_ids=book_ids,
            tfidf_matrix=tfidf_matrix,
            meta_map=meta_map,
            mode=mode,
            n=max(ks) * 5,   # geniş liste üret
        )

        for k in ks:
            results[k]["p"].append(precision_at_k(recs, relevant, k))
            results[k]["r"].append(recall_at_k(recs, relevant, k))
            results[k]["map"].append(average_precision_at_k(recs, relevant, k))
            results[k]["ndcg"].append(ndcg_at_k(recs, relevant, k))

    # ortalamalar
    mean_results = {}
    for k in ks:
        mean_results[k] = {
            "Precision": float(np.mean(results[k]["p"])),
            "Recall": float(np.mean(results[k]["r"])),
            "MAP": float(np.mean(results[k]["map"])),
            "NDCG": float(np.mean(results[k]["ndcg"])),
        }
    return mean_results


def print_table(title, mean_results, ks):
    print(f"\n=== {title} ===")
    header = "K  | Precision | Recall | MAP | NDCG"
    print(header)
    print("-" * len(header))
    for k in ks:
        m = mean_results[k]
        print(
            f"{k:<3}| "
            f"{m['Precision']:.4f}    | "
            f"{m['Recall']:.4f} | "
            f"{m['MAP']:.4f} | "
            f"{m['NDCG']:.4f}"
        )


def main():
    random.seed(42)
    np.random.seed(42)

    ks = [5, 10, 20]
    SAMPLE_USERS = 1000
    MIN_RATINGS_PER_USER = 8  # leave-2-out için 8 iyi

    db = SessionLocal()

    print("DB'den veriler çekiliyor...")
    rows = db.execute(select(Rating.user_id, Rating.book_id, Rating.rating)).all()
    user_to_ratings = defaultdict(list)
    for u, b, r in rows:
        user_to_ratings[int(u)].append((int(b), int(r)))

    meta_rows = db.execute(select(Book.book_id, Book.ratings_count, Book.average_rating)).all()
    meta_map = {int(m[0]): (int(m[1] or 0), float(m[2] or 0.0)) for m in meta_rows}

    print("TF-IDF hazırlanıyor (title+authors+tags)...")
    book_ids, tfidf_matrix = build_tfidf(db)

    candidates = [u for u, lst in user_to_ratings.items() if len(lst) >= MIN_RATINGS_PER_USER]
    random.shuffle(candidates)
    users = candidates[:min(SAMPLE_USERS, len(candidates))]
    print(f"Değerlendirilen kullanıcı: {len(users)} | K={ks}")

    content_res = evaluate_model(db, user_to_ratings, book_ids, tfidf_matrix, meta_map, users, ks, mode="content")
    hybrid_res = evaluate_model(db, user_to_ratings, book_ids, tfidf_matrix, meta_map, users, ks, mode="hybrid")

    print_table("Content-only (TF-IDF)", content_res, ks)
    print_table("Hybrid (TF-IDF + popularity + avg_rating)", hybrid_res, ks)

    db.close()


if __name__ == "__main__":
    main()
