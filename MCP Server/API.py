from fastapi import FastAPI, HTTPException
from mcpserver import collection, find_movie_by_title
from pydantic import BaseModel
from typing import Optional

class Movie(BaseModel):
    title: str
    genre: str
    releaseDate: str
    rating: int

app = FastAPI()

@app.get("/api/movies")
async def get_all_movies():
    """Get all movies from collection"""
    try:
        movies = list(collection.find({}, {"_id": 0}))
        if not movies:
            raise HTTPException(status_code=404, detail="No movies found")
        return {"movies": movies}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/movies/{title}")
async def get_movie_by_title(title: str):
    """Get movie by title"""
    try:
        result = find_movie_by_title(title)
        if "error" in result:
            raise HTTPException(status_code=404, detail="Movie not found")
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/movies")
async def add_movie(movie: Movie):
    """Add new movie"""
    try:
        movie_dict = movie.dict()
        existing_movie = collection.find_one({"title": movie_dict["title"]})
        if existing_movie:
            raise HTTPException(status_code=400, detail="Movie already exists")
        collection.insert_one(movie_dict)
        return {"message": "Movie added successfully", "movie": movie_dict}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))