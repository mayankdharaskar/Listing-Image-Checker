# backend/app/ocr.py
from .utils import UPLOAD_DIR, TESSERACT_CMD
from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from typing import Dict
from PIL import Image
import pytesseract
import uuid
from .utils import UPLOAD_DIR, TESSERACT_CMD
from .llm_check import analyze_text_with_openai

# ensure pytesseract points to the binary if provided
if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

router = APIRouter()

def ocr_image_get_text_and_boxes(image_path: str) -> Dict:
    img = Image.open(image_path).convert("RGB")
    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

    words = []
    lines = []
    n = len(data['level'])
    prev_block = prev_par = prev_line = -1
    current_line = None
    for i in range(n):
        text = data['text'][i].strip()
        if text == "":
            continue
        x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
        conf_raw = data['conf'][i]
        try:
            conf = int(float(conf_raw))
        except:
            conf = -1

        words.append({"text": text, "bbox": [x, y, x + w, y + h], "conf": conf})

        block = data['block_num'][i]
        par = data['par_num'][i]
        line = data['line_num'][i]
        if (block, par, line) != (prev_block, prev_par, prev_line):
            current_line = {"line_text": text, "bbox": [x, y, x + w, y + h], "conf": conf}
            lines.append(current_line)
            prev_block, prev_par, prev_line = block, par, line
        else:
            current_line["line_text"] += " " + text
            x1, y1, x2, y2 = current_line["bbox"]
            nx1, ny1, nx2, ny2 = x, y, x + w, y + h
            current_line["bbox"] = [min(x1, nx1), min(y1, ny1), max(x2, nx2), max(y2, ny2)]
            current_line["conf"] = int((current_line.get("conf", 0) + conf) / 2)

    full_text = " ".join([l["line_text"] for l in lines])
    return {"full_text": full_text, "lines": lines, "words": words}

@router.post("/check-image", summary="Upload an image and run OCR + grammar check")
async def check_image(file: UploadFile = File(...)):
    # Save uploaded file
    ext = "." + file.filename.split(".")[-1] if "." in file.filename else ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    path = UPLOAD_DIR / filename
    content = await file.read()
    with open(path, "wb") as f:
        f.write(content)

    # OCR
    try:
        ocr_res = ocr_image_get_text_and_boxes(str(path))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR failed: {e}")

    if not ocr_res["full_text"].strip():
        return JSONResponse({"ocr": ocr_res, "llm": None, "message": "No text found in image."})

    # LLM analysis (may raise RuntimeError if OPENAI key missing)
    try:
        llm_res = analyze_text_with_openai(ocr_res["full_text"])
    except Exception as e:
        llm_res = {"corrected_text": ocr_res["full_text"], "line_replacements": [], "headlines": [], "issues": [], "image_score": 0, "notes": f"LLM error: {e}"}

    return {"ocr": ocr_res, "llm": llm_res}