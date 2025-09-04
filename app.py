from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl
import string
import random
import sqlite3

app = FastAPI(title="Neat URL Shortener")

# Initialize SQLite DB
conn = sqlite3.connect('url_shortener.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''
CREATE TABLE IF NOT EXISTS urls (
    short_key TEXT PRIMARY KEY,
    original_url TEXT NOT NULL
)
''')
conn.commit()

class URLItem(BaseModel):
    url: HttpUrl

def generate_short_key(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

@app.post("/api/shorten", summary="Create short URL")
def shorten_url(item: URLItem):
    url_str = str(item.url)
    cursor.execute("SELECT short_key FROM urls WHERE original_url = ?", (url_str,))
    row = cursor.fetchone()
    if row:
        return {"short_url": f"{get_base_url()}/r/{row[0]}"}
    
    short_key = generate_short_key()
    while cursor.execute("SELECT 1 FROM urls WHERE short_key = ?", (short_key,)).fetchone():
        short_key = generate_short_key()

    cursor.execute("INSERT INTO urls (short_key, original_url) VALUES (?, ?)", (short_key, url_str))
    conn.commit()
    return {"short_url": f"{get_base_url()}/r/{short_key}"}

@app.get("/r/{short_key}", summary="Redirect to original URL")
def redirect_to_url(short_key: str):
    cursor.execute("SELECT original_url FROM urls WHERE short_key = ?", (short_key,))
    row = cursor.fetchone()
    if row:
        return RedirectResponse(row[0])
    raise HTTPException(status_code=404, detail="URL not found")

@app.get("/", include_in_schema=False)
def home():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/index.html")

# Serving static files (frontend)
app.mount("/", StaticFiles(directory="static", html=True), name="static")

def get_base_url():
    # For local development, redirect to localhost.  
    # When deployed, update or detect URL accordingly.
    return "http://localhost:8000"

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
