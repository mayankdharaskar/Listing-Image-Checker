# (paste the content above exactly here)
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

# load .env (if present)
load_dotenv()

# create FastAPI instance BEFORE using it
app = FastAPI(title="Listing Image Checker API")

# CORS (allow local frontend to call the API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],         # in prod restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Server is running fine!"}

# include router if app.ocr defines `router`
try:
    from .ocr import router as ocr_router
    app.include_router(ocr_router, prefix="/api/v1")
except Exception as e:
    # safe fallback: print error to server logs but keep app running
    print("Could not include ocr router:", e)