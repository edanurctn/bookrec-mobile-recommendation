from sqlalchemy import Column, Integer, String, Float, BigInteger, ForeignKey, Index
from .db import Base

class Book(Base):
    __tablename__ = "books"

    book_id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    authors = Column(String, index=True)
    average_rating = Column(Float, nullable=True)
    ratings_count = Column(BigInteger, nullable=True)
    image_url = Column(String, nullable=True)
    small_image_url = Column(String, nullable=True)
    isbn = Column(String, nullable=True)
    language_code = Column(String, nullable=True)
    original_publication_year = Column(Integer, nullable=True)

class Rating(Base):
    __tablename__ = "ratings"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer, index=True, nullable=False)
    book_id = Column(Integer, ForeignKey("books.book_id"), index=True, nullable=False)
    rating = Column(Integer, nullable=False)

    __table_args__ = (
        Index("ix_ratings_user_book", "user_id", "book_id"),
    )

class Tag(Base):
    __tablename__ = "tags"
    tag_id = Column(Integer, primary_key=True, index=True)
    tag_name = Column(String, index=True)

class BookTag(Base):
    __tablename__ = "book_tags"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    goodreads_book_id = Column(Integer, index=True, nullable=False)
    tag_id = Column(Integer, index=True, nullable=False)
    count = Column(Integer, nullable=True)
