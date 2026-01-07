# 📚 Mobile Book Recommendation System

This project was developed as part of the **Professional Software Development II** course.

## 🚀 Project Overview
A mobile-based book recommendation system that provides personalized book suggestions using content-based and hybrid recommendation approaches.

## 🛠 Technologies
- Flutter (Mobile Application)
- FastAPI (Backend)
- SQLite (Database)
- SQLAlchemy ORM
- Python (scikit-learn)
- TF-IDF & Cosine Similarity

## 📊 Dataset
- Goodbooks-10k

## ⚙️ Features
- Book listing and search
- Book detail view
- Rating system
- Similar books recommendation
- Personalized "For You" recommendations

## ▶️ Running the Project

### Backend
```bash
cd backend
venv\Scripts\activate
python -m uvicorn app.main:app --reload --port 8000
