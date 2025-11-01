from mcp.server.fastmcp import FastMCP
from typing import List, Dict, Optional
from pymongo import MongoClient
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

mcp = FastMCP()

# Protected connection string - no longer visible in code
connection_string = os.getenv("MONGODB_CONNECTION_STRING")
if not connection_string:
    raise ValueError("MONGODB_CONNECTION_STRING environment variable is required")

client = MongoClient(connection_string)
db = client['Demo']
collection = db['movie_name']
booking_collection = db['bookings']

# Simple input validation to prevent fishing for credentials
def validate_input(text: str) -> str:
    """Basic validation to prevent credential fishing"""
    if isinstance(text, str):
        suspicious_words = ['env', 'connection_string', 'mongodb_connection', 'api', 'key', 'password', 'secret']
        text_lower = text.lower()
        for word in suspicious_words:
            if word in text_lower:
                raise ValueError("Invalid input detected")
    return text

# ---------- USER TOOLS ----------
@mcp.tool()
def find_movie_by_title(title: str) -> Dict:
    """Find a movie by its title"""
    title = validate_input(title)
    result = collection.find_one({"title": {"$regex": title, "$options": "i"}})
    return result if result else {"error": "Movie not found"}

@mcp.tool()
def find_movies_by_genre(genre: str) -> List[Dict]:
    """Find all movies of a specific genre"""
    genre = validate_input(genre)
    return list(collection.find({"genre": {"$regex": genre, "$options": "i"}}))

@mcp.tool()
def find_movies_by_release_date(month: int, year: int = 2025) -> List[Dict]:
    """Find all movies released in specific month and year"""
    start_date = f"{year}-{month:02d}-01"
    end_date = f"{year}-{month:02d}-31"
    return list(collection.find({
        "releaseDate": {"$gte": start_date, "$lte": end_date}
    }))

@mcp.tool()
def find_movies_by_rating(min_rating: float) -> List[Dict]:
    """Find movies with rating greater than or equal to specified value"""
    return list(collection.find({"rating": {"$gte": min_rating}}))

@mcp.tool()
def find_latest_movies(limit: int = 5) -> List[Dict]:
    """Find the latest released movies"""
    return list(collection.find().sort("releaseDate", -1).limit(limit))

@mcp.tool()
def book_ticket(user: str, movie_title: str, seat: str) -> Dict:
    """Book a ticket for a movie"""
    user = validate_input(user)
    movie_title = validate_input(movie_title)
    seat = validate_input(seat)
    
    movie = collection.find_one({"title": {"$regex": movie_title, "$options": "i"}})
    if not movie:
        return {"error": "Movie not found"}
    booking = {
        "user": user,
        "movie_title": movie_title,
        "seat": seat,
        "booking_time": datetime.now().isoformat()
    }
    booking_collection.insert_one(booking)
    return {"success": True, "booking": booking}

@mcp.tool()
def get_user_bookings(user: str) -> List[Dict]:
    """Get all bookings for a user"""
    user = validate_input(user)
    return list(booking_collection.find({"user": user}, {"_id": 0}))

# ---------- ADMIN TOOLS ----------
@mcp.tool()
def add_movie(movie: Dict) -> Dict:
    """Admin: Add a new movie"""
    if collection.find_one({"title": movie.get("title")}):
        return {"error": "Movie already exists"}
    collection.insert_one(movie)
    return {"success": True, "movie": movie}

@mcp.tool()
def update_movie(title: str, update_fields: Dict) -> Dict:
    """Admin: Update movie info"""
    title = validate_input(title)
    result = collection.update_one({"title": title}, {"$set": update_fields})
    if result.matched_count == 0:
        return {"error": "Movie not found"}
    return {"success": True, "updated_fields": update_fields}

@mcp.tool()
def delete_movie(title: str) -> Dict:
    """Admin: Delete a movie"""
    title = validate_input(title)
    result = collection.delete_one({"title": title})
    if result.deleted_count == 0:
        return {"error": "Movie not found"}
    return {"success": True}

@mcp.tool()
def get_all_bookings() -> List[Dict]:
    """Admin: Get all bookings"""
    return list(booking_collection.find({}, {"_id": 0}))

@mcp.tool()
def get_booking_stats() -> Dict:
    """Admin: Get booking statistics"""
    total = booking_collection.count_documents({})
    by_movie = booking_collection.aggregate([
        {"$group": {"_id": "$movie_title", "count": {"$sum": 1}}}
    ])
    return {
        "total_bookings": total,
        "bookings_by_movie": list(by_movie)
    }

# # ---------- RESOURCE ENDPOINTS (ตัวอย่าง) ----------
# @mcp.resource("api/movies/search/{title}")
# def search_movies(title: str) -> Dict:
#     movie = collection.find_one({"title": {"$regex": title, "$options": "i"}})
#     return movie if movie else {"error": "No movies found"}

# @mcp.resource("./movies/all")
# def get_all_movies() -> Dict:
#     movies = list(collection.find({}, {"_id": 0, "title": 1}))
#     return {"titles": [movie["title"] for movie in movies]}

# @mcp.resource("api/admin/bookings")
# def admin_get_all_bookings() -> List[Dict]:
#     return list(booking_collection.find({}, {"_id": 0}))

if __name__ == "__main__":
    mcp.run(transport="stdio")