from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Set this env var or modify the default if tesseract is in a non-standard location
# on Apple Silicon Homebrew: /opt/homebrew/bin/tesseract
# on Intel Homebrew: /usr/local/bin/tesseract
TESSERACT_CMD = os.environ.get("TESSERACT_CMD", None)
