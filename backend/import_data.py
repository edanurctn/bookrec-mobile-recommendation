import os
import pandas as pd
from app.db import engine
from app.models import Base

# data klasörünün yolu
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "..", "data")

BOOKS_CSV = os.path.join(DATA_DIR, "books.csv")
RATINGS_CSV = os.path.join(DATA_DIR, "ratings.csv")

TAGS_CSV = os.path.join(DATA_DIR, "tags.csv")
BOOK_TAGS_CSV = os.path.join(DATA_DIR, "book_tags.csv")

def main():
    print("📁 Data klasörü:", DATA_DIR)

    if not os.path.exists(BOOKS_CSV):
        raise FileNotFoundError(f"books.csv bulunamadı: {BOOKS_CSV}")
    if not os.path.exists(RATINGS_CSV):
        raise FileNotFoundError(f"ratings.csv bulunamadı: {RATINGS_CSV}")
    
    if not os.path.exists(BOOK_TAGS_CSV):
        alt = os.path.join(DATA_DIR, "books_tags.csv")
        if os.path.exists(alt):
            BOOK_TAGS_CSV = alt

    print("🧱 Veritabanı tabloları oluşturuluyor...")
    Base.metadata.create_all(bind=engine)

    # -------- BOOKS --------
    print("📚 books.csv okunuyor...")
    books = pd.read_csv(BOOKS_CSV)

    required_cols = [
        "book_id",
        "title",
        "authors",
        "average_rating",
        "ratings_count",
        "image_url",
        "small_image_url",
        "isbn",
        "language_code",
        "original_publication_year",
    ]

    available_cols = [c for c in required_cols if c in books.columns]
    books = books[available_cols]

    print(f"📘 Kitap sayısı: {len(books)}")

    books.to_sql(
        "books",
        engine,
        if_exists="replace",
        index=False,
        chunksize=5000
    )

    print("✅ Books tablosu yüklendi")

    # -------- RATINGS --------
    print("⭐ ratings.csv okunuyor...")
    ratings = pd.read_csv(RATINGS_CSV)

    ratings = ratings[["user_id", "book_id", "rating"]]

    print(f"⭐ Rating sayısı: {len(ratings)}")

    ratings.to_sql(
        "ratings",
        engine,
        if_exists="replace",
        index=False,
        chunksize=20000
    )
    
    # -------- TAGS (opsiyonel ama önerilen) --------
if os.path.exists(TAGS_CSV) and os.path.exists(BOOK_TAGS_CSV):
    print("🏷️ tags.csv okunuyor...")
    tags = pd.read_csv(TAGS_CSV)  # tag_id, tag_name
    tags = tags[["tag_id", "tag_name"]]
    print(f"🏷️ Tag sayısı: {len(tags)}")
    tags.to_sql("tags", engine, if_exists="replace", index=False, chunksize=5000)
    print("✅ Tags tablosu yüklendi")

    print("🔗 book_tags.csv okunuyor...")
    book_tags = pd.read_csv(BOOK_TAGS_CSV)  # goodreads_book_id, tag_id, count
    # bazı datasetlerde kolon isimleri farklı olabiliyor; en yaygını:
    needed = ["goodreads_book_id", "tag_id", "count"]
    book_tags = book_tags[needed]
    print(f"🔗 Book-Tag satır sayısı: {len(book_tags)}")
    book_tags.to_sql("book_tags", engine, if_exists="replace", index=False, chunksize=20000)
    print("✅ Book_Tags tablosu yüklendi")
else:
    print("ℹ️ tags.csv veya book_tags.csv bulunamadı; tags import atlandı.")


    print("✅ Ratings tablosu yüklendi")

    print("🎉 IMPORT TAMAMLANDI")

if __name__ == "__main__":
    main()
