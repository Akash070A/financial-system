from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from .database import engine, Base
from .api import router as api_router
from .config import settings
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.VERSION,
    description="Professional Finance Backend System"
)

# Mount static files
static_path = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_path):
    os.makedirs(static_path)
    
app.mount("/ui", StaticFiles(directory=static_path, html=True), name="static")

@app.get("/")
def root():
    return RedirectResponse(url="/ui/index.html")

app.include_router(api_router)
