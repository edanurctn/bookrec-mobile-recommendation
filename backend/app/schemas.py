from pydantic import BaseModel
from typing import Optional

class BookOut(BaseModel):
    book_id: int
    title: Optional[str] = None
    authors: Optional[str] = None
    average_rating: Optional[float] = None
    ratings_count: Optional[int] = None
    image_url: Optional[str] = None
    small_image_url: Optional[str] = None
    isbn: Optional[str] = None
    language_code: Optional[str] = None
    original_publication_year: Optional[int] = None

    class Config:
        from_attributes = True

class RatingIn(BaseModel):
    user_id: int
    book_id: int
    rating: int