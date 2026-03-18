from fastapi import FastAPI, Query, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional

app = FastAPI()
# Q1: Root Endpoint
@app.get("/")
def home():
    return {"message": "Welcome to City Public Library"}
# Q2: Books Data
books = [
    {"id": 1, "title": "Python Basics", "author": "John Doe", "genre": "Tech", "is_available": True},
    {"id": 2, "title": "AI Revolution", "author": "Jane Smith", "genre": "Science", "is_available": True},
    {"id": 3, "title": "History of India", "author": "R. Sharma", "genre": "History", "is_available": False},
    {"id": 4, "title": "Mystery Night", "author": "A. Christie", "genre": "Fiction", "is_available": True},
    {"id": 5, "title": "Data Science", "author": "Andrew Ng", "genre": "Tech", "is_available": False},
    {"id": 6, "title": "Space Journey", "author": "Carl Sagan", "genre": "Science", "is_available": True},
]

borrow_records = []
record_counter = 1
queue = []
# Helper Functions (Q7)
def find_book(book_id):
    for book in books:
        if book["id"] == book_id:
            return book
    return None


def calculate_due_date(days, member_type="regular"):
    if member_type == "premium":
        days = min(days, 60)
    else:
        days = min(days, 30)

    return f"Return by: Day {15 + days}"


def filter_books_logic(genre=None, author=None, is_available=None):
    result = books

    if genre is not None:
        result = [b for b in result if b["genre"].lower() == genre.lower()]

    if author is not None:
        result = [b for b in result if author.lower() in b["author"].lower()]

    if is_available is not None:
        result = [b for b in result if b["is_available"] == is_available]

    return result
# Q5: Summary
@app.get("/books/summary")
def summary():
    total = len(books)
    available = sum(1 for b in books if b["is_available"])
    borrowed = total - available

    genre_count = {}
    for b in books:
        genre_count[b["genre"]] = genre_count.get(b["genre"], 0) + 1

    return {
        "total_books": total,
        "available": available,
        "borrowed": borrowed,
        "genre_breakdown": genre_count
    }
# Q10: Filter Books

@app.get("/books/filter")
def filter_books(
    genre: Optional[str] = None,
    author: Optional[str] = None,
    is_available: Optional[bool] = None
):
    result = filter_books_logic(genre, author, is_available)
    return {"count": len(result), "books": result}


# Q11: Add Book

class NewBook(BaseModel):
    title: str = Field(..., min_length=2)
    author: str = Field(..., min_length=2)
    genre: str = Field(..., min_length=2)
    is_available: bool = True


@app.post("/books", status_code=201)
def add_book(book: NewBook):
    for b in books:
        if b["title"].lower() == book.title.lower():
            raise HTTPException(status_code=400, detail="Duplicate title")

    new_id = max(b["id"] for b in books) + 1

    new_book = book.dict()
    new_book["id"] = new_id

    books.append(new_book)
    return new_book
# Q16: Search Books

@app.get("/books/search")
def search_books(keyword: str):
    result = [
        b for b in books
        if keyword.lower() in b["title"].lower()
        or keyword.lower() in b["author"].lower()
    ]

    return {"total_found": len(result), "books": result}

# Q17: Sort Books

@app.get("/books/sort")
def sort_books(sort_by: str = "title", order: str = "asc"):
    if sort_by not in ["title", "author", "genre"]:
        raise HTTPException(status_code=400, detail="Invalid sort_by")

    if order not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid order")

    sorted_books = sorted(books, key=lambda x: x[sort_by])

    if order == "desc":
        sorted_books.reverse()

    return {"sorted_by": sort_by, "order": order, "books": sorted_books}
# Q18: Pagination
@app.get("/books/page")
def paginate_books(page: int = 1, limit: int = 3):
    total = len(books)
    start = (page - 1) * limit
    end = start + limit

    return {
        "total": total,
        "total_pages": (total + limit - 1) // limit,
        "page": page,
        "limit": limit,
        "books": books[start:end]
    }
# Q20: Combined Browse

@app.get("/books/browse")
def browse_books(
    keyword: Optional[str] = None,
    sort_by: str = "title",
    order: str = "asc",
    page: int = 1,
    limit: int = 3
):
    result = books

    if keyword:
        result = [
            b for b in result
            if keyword.lower() in b["title"].lower()
            or keyword.lower() in b["author"].lower()
        ]

    result = sorted(result, key=lambda x: x[sort_by])
    if order == "desc":
        result.reverse()

    start = (page - 1) * limit
    end = start + limit

    return {
        "keyword": keyword,
        "sort_by": sort_by,
        "order": order,
        "page": page,
        "limit": limit,
        "results": result[start:end]
    }

# Q3: Get Book by ID
@app.get("/books/{book_id}")
def get_book(book_id: int):
    book = find_book(book_id)
    if not book:
        return {"error": "Book not found"}
    return book
# Q2: Get All Books
@app.get("/books")
def get_books():
    available_count = sum(1 for b in books if b["is_available"])
    return {
        "total": len(books),
        "available_count": available_count,
        "books": books
    }

# Q4: Borrow Records GET
@app.get("/borrow-records")
def get_records():
    return {"total": len(borrow_records), "records": borrow_records}
# Q6 + Q9: Pydantic Model

class BorrowRequest(BaseModel):
    member_name: str = Field(..., min_length=2)
    member_id: str = Field(..., min_length=4)
    book_id: int = Field(..., gt=0)
    borrow_days: int = Field(..., gt=0, le=60)
    member_type: str = "regular"

# Q8: Borrow Book

@app.post("/borrow")
def borrow_book(data: BorrowRequest):
    global record_counter

    book = find_book(data.book_id)

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    if not book["is_available"]:
        raise HTTPException(status_code=400, detail="Book already borrowed")

    book["is_available"] = False

    record = {
        "record_id": record_counter,
        "member_name": data.member_name,
        "book_id": data.book_id,
        "due_date": calculate_due_date(data.borrow_days, data.member_type)
    }

    borrow_records.append(record)
    record_counter += 1

    return record

# Q12: Update Book

@app.put("/books/{book_id}")
def update_book(
    book_id: int,
    genre: Optional[str] = None,
    is_available: Optional[bool] = None
):
    book = find_book(book_id)

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    if genre is not None:
        book["genre"] = genre

    if is_available is not None:
        book["is_available"] = is_available

    return book


# Q13: Delete Book
@app.delete("/books/{book_id}")
def delete_book(book_id: int):
    book = find_book(book_id)

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    books.remove(book)
    return {"message": f"{book['title']} deleted"}

# Q14: Queue
@app.post("/queue/add")
def add_to_queue(member_name: str, book_id: int):
    book = find_book(book_id)

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    if book["is_available"]:
        return {"message": "Book is available, no need to queue"}

    queue.append({"member_name": member_name, "book_id": book_id})
    return {"message": "Added to queue"}


@app.get("/queue")
def get_queue():
    return queue

# Q15: Return Book

@app.post("/return/{book_id}")
def return_book(book_id: int):
    global record_counter

    book = find_book(book_id)

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    book["is_available"] = True

    for q in queue:
        if q["book_id"] == book_id:
            book["is_available"] = False

            record = {
                "record_id": record_counter,
                "member_name": q["member_name"],
                "book_id": book_id,
                "due_date": calculate_due_date(7)
            }

            borrow_records.append(record)
            queue.remove(q)
            record_counter += 1

            return {"message": "returned and re-assigned"}

    return {"message": "returned and available"}

# Q19: Borrow Search + Pagination
@app.get("/borrow-records/search")
def search_records(member_name: str):
    result = [r for r in borrow_records if member_name.lower() in r["member_name"].lower()]
    return {"count": len(result), "records": result}


@app.get("/borrow-records/page")
def paginate_records(page: int = 1, limit: int = 2):
    total = len(borrow_records)
    start = (page - 1) * limit
    end = start + limit

    return {
        "total": total,
        "page": page,
        "records": borrow_records[start:end]
    }
