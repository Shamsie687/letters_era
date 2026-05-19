from fastapi import FastAPI, Request, Form, Depends, HTTPException, status, Response, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import database
import os
import secrets
from datetime import datetime

app = FastAPI()

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create static directory if it doesn't exist
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "secret")
SESSION_TOKEN = secrets.token_hex(16) # Simple in-memory session for this demo

@app.on_event("startup")
def startup():
    database.init_db()

# Middleware for visit tracking (naive approach)
@app.middleware("http")
async def track_visits(request: Request, call_next):
    # Only track GET requests to main HTML pages
    if request.method == "GET" and (request.url.path == "/" or request.url.path == "/dashboard"):
        ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "unknown")
        database.log_visit(ip, user_agent, request.url.path)
    
    response = await call_next(request)
    return response

# HTML Routes
@app.get("/", response_class=HTMLResponse)
async def read_index():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/login", response_class=HTMLResponse)
async def read_login():
    with open("static/login.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/dashboard", response_class=HTMLResponse)
async def read_dashboard(session: str = Cookie(None)):
    if session != SESSION_TOKEN:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    with open("static/dashboard.html", "r", encoding="utf-8") as f:
        return f.read()

# API Routes
@app.post("/api/login")
async def api_login(response: Response, password: str = Form(...)):
    if password == ADMIN_PASSWORD:
        response.set_cookie(key="session", value=SESSION_TOKEN, httponly=True)
        return {"success": True}
    raise HTTPException(status_code=401, detail="Invalid password")

@app.post("/api/logout")
async def api_logout(response: Response):
    response.delete_cookie("session")
    return {"success": True}

@app.post("/api/letters")
async def api_create_letter(request: Request, content: str = Form(...), stamp: str = Form(...), sender_name: str = Form("Anonymous")):
    ip = request.client.host if request.client else "unknown"
    # Ensure it's never truly empty if they uncheck anonymous but don't type a name
    final_name = sender_name.strip() if sender_name.strip() else "Anonymous"
    database.create_letter(content, stamp, ip, final_name)
    return {"success": True}

# Protected API Routes
def verify_session(session: str = Cookie(None)):
    if session != SESSION_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")

@app.get("/api/dashboard-data", dependencies=[Depends(verify_session)])
async def api_dashboard_data():
    letters = database.get_all_letters()
    analytics = database.get_analytics()
    return {
        "letters": letters,
        "analytics": analytics
    }

@app.put("/api/letters/{letter_id}/archive", dependencies=[Depends(verify_session)])
async def api_archive_letter(letter_id: int):
    database.update_letter_status(letter_id, 'archived')
    return {"success": True}

@app.delete("/api/letters/{letter_id}", dependencies=[Depends(verify_session)])
async def api_delete_letter(letter_id: int):
    database.delete_letter(letter_id)
    return {"success": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
