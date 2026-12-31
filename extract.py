# Copyright (c) 2026 Bryan C. Hood
# SPDX-License-Identifier: MIT
"""
Turn an attached file into text the advisors can read.

Runs on the user's PC inside the console. Order of preference:
  1. Read the text locally (PDF, Word, Excel, PowerPoint, plain text). Nothing leaves the PC.
  2. If there is no text to read (a photo, a screenshot, a scanned PDF), ask Gemini to
     transcribe and describe it. That sends the file to Google, so the result says so.
Old binary Office formats (.doc, .xls, .ppt), audio, video and archives are refused with a reason.
"""
import base64
import io
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
_WHEEL = os.path.join(HERE, "vendor", "pypdf-7.4.2-py3-none-any.whl")   # pure Python, BSD-3, imported from the wheel file
if os.path.exists(_WHEEL) and _WHEEL not in sys.path:
    sys.path.insert(0, _WHEEL)

MAX_CHARS = 400_000          # about 100k tokens; longer files are cut, and the note says so
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
               ".heic": "image/heic", ".heif": "image/heif", ".gif": "image/gif", ".bmp": "image/bmp"}
REFUSED = {
    ".doc": "old Word format. Open it in Word and Save As .docx, then attach that.",
    ".xls": "old Excel format. Open it in Excel and Save As .xlsx, then attach that.",
    ".ppt": "old PowerPoint format. Open it and Save As .pptx, then attach that.",
    ".zip": "a zip archive. Unzip it and attach the files inside.",
    ".7z": "an archive. Unzip it and attach the files inside.", ".rar": "an archive. Unzip it and attach the files inside.",
    ".exe": "a program, not a document.", ".msi": "an installer, not a document.", ".dll": "a program file, not a document.",
    ".mp3": "audio. The console can't listen to audio yet.", ".m4a": "audio. The console can't listen to audio yet.",
    ".wav": "audio. The console can't listen to audio yet.", ".mp4": "video. The console can't watch video yet.",
    ".mov": "video. The console can't watch video yet.",
}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


class ExtractError(Exception):
    pass


def _xml(z, name):
    with z.open(name) as f:
        return ET.parse(f).getroot()


def read_docx(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = _xml(z, "word/document.xml")
    body = root.find(f"{W}body")
    out = []

    def para(p):
        bits = []
        for el in p.iter():
            if el.tag == f"{W}t" and el.text:
                bits.append(el.text)
            elif el.tag == f"{W}tab":
                bits.append("\t")
            elif el.tag in (f"{W}br", f"{W}cr"):
                bits.append("\n")
        style = p.find(f"{W}pPr/{W}pStyle")
        text = "".join(bits).strip()
        if text and style is not None and re.match(r"(?i)heading(\d)", style.get(f"{W}val", "")):
            text = "#" * int(re.match(r"(?i)heading(\d)", style.get(f"{W}val")).group(1)) + " " + text
        return text

    for el in (body if body is not None else []):
        if el.tag == f"{W}p":
            t = para(el)
            if t:
                out.append(t)
        elif el.tag == f"{W}tbl":
            for row in el.iter(f"{W}tr"):
                cells = [" ".join(para(p) for p in tc.iter(f"{W}p")).strip() for tc in row.iter(f"{W}tc")]
                out.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    return "\n\n".join(out)


def read_pptx(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        slides = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                        key=lambda n: int(re.findall(r"\d+", n)[-1]))
        out = []
        for i, n in enumerate(slides, 1):
            root = _xml(z, n)
            paras = []
            for p in root.iter(f"{A}p"):
                t = "".join(r.text or "" for r in p.iter(f"{A}t")).strip()
                if t:
                    paras.append(t)
            notes = f"ppt/notesSlides/notesSlide{re.findall(r'[0-9]+', n)[-1]}.xml"
            note_text = ""
            if notes in z.namelist():
                nroot = _xml(z, notes)
                note_text = " ".join((t.text or "") for t in nroot.iter(f"{A}t")).strip()
            out.append(f"## Slide {i}\n" + "\n".join(paras) + (f"\n\nSpeaker notes: {note_text}" if note_text else ""))
    return "\n\n".join(out)


def _col(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(data, max_rows=2000):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in _xml(z, "xl/sharedStrings.xml").iter(f"{S}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{S}t")))
        wb = _xml(z, "xl/workbook.xml")
        titles = [s.get("name") for s in wb.iter(f"{S}sheet")]
        sheets = sorted((n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n)),
                        key=lambda n: int(re.findall(r"\d+", n)[-1]))
        out = []
        for idx, n in enumerate(sheets):
            rows, cut = [], False
            for r in _xml(z, n).iter(f"{S}row"):
                if len(rows) >= max_rows:
                    cut = True
                    break
                vals = {}
                for c in r.iter(f"{S}c"):
                    v = c.find(f"{S}v")
                    t = c.get("t")
                    if t == "inlineStr":
                        val = "".join(x.text or "" for x in c.iter(f"{S}t"))
                    elif v is None:
                        continue
                    elif t == "s":
                        val = shared[int(v.text)] if v.text and int(v.text) < len(shared) else ""
                    else:
                        val = v.text or ""
                    vals[_col(c.get("r", "A1"))] = val.replace("\t", " ").replace("\n", " ")
                if vals:
                    rows.append("\t".join(vals.get(i, "") for i in range(max(vals) + 1)))
            title = titles[idx] if idx < len(titles) else f"Sheet {idx + 1}"
            out.append(f"## Sheet: {title} (tab-separated)\n" + "\n".join(rows) +
                       (f"\n[Only the first {max_rows} rows are included.]" if cut else ""))
    return "\n\n".join(out)


def read_pdf(data):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ExtractError("the PDF reader (pypdf) is missing from the Console\\vendor folder.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise ExtractError("this PDF is password-protected. Save an unlocked copy and attach that.")
        pages = []
        for i, page in enumerate(reader.pages, 1):
            t = (page.extract_text() or "").strip()
            pages.append(f"[Page {i}]\n{t}" if t else f"[Page {i}: no text]")
        return "\n\n".join(pages), len(reader.pages)
    except ExtractError:
        raise
    except Exception as e:
        raise ExtractError(f"couldn't read this PDF ({type(e).__name__}).")


def read_text(data):
    if b"\x00" in data[:4096]:
        raise ExtractError("this looks like a binary file, not text, and the console doesn't know how to read it.")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def ask_gemini(T, config, data, mime, name, scanned):
    """Have Gemini transcribe and describe a picture or a scanned PDF. Returns text."""
    g = config["team"].get("Gemini")
    if not g or not T.has_key(g):
        raise ExtractError("reading pictures and scanned pages needs Gemini, and Gemini isn't set up or hasn't "
                           "passed its safety test. Run Check Team.")
    key = os.environ.get(g["key_env"], "").strip()
    what = "scanned document" if scanned else "image"
    prompt = (f"You are preparing an attached {what} named '{name}' so other AI advisors, who cannot see it, can "
              "work from it. 1) Transcribe every word of visible text exactly, keeping its layout as Markdown "
              "(headings, lists, tables). 2) Then, under 'Description', describe what the image shows: people, "
              "objects, charts and their values, numbers, dates, anything a reader would need. Do not interpret "
              "or advise. Say plainly if something is unreadable.")
    body = {"contents": [{"role": "user", "parts": [{"inline_data": {"mime_type": mime,
                                                                       "data": base64.b64encode(data).decode()}},
                                                      {"text": prompt}]}]}
    url = g["url"].replace("{model}", g["model"])
    try:
        text, _, _ = T.gemini_stream(url, key, body, 240)
    except RuntimeError as e:
        raise ExtractError(f"Gemini couldn't read it: {str(e)[:200]}")
    if not text.strip():
        raise ExtractError("Gemini returned nothing for this file.")
    return text.strip()


def extract(T, config, name, data):
    """Returns {"text": ..., "note": ...} or raises ExtractError."""
    ext = os.path.splitext(name.lower())[1]
    if ext in REFUSED:
        raise ExtractError(f"{name} is {REFUSED[ext]}")
    note = ""
    if ext == ".pdf":
        text, n = read_pdf(data)
        letters = len(re.sub(r"\[Page \d+(: no text)?\]|\s", "", text))
        if letters < 40 * max(n, 1) * 0.3:          # almost no text: a scan or a picture-only PDF
            text = ask_gemini(T, config, data, "application/pdf", name, scanned=True)
            note = "scanned PDF, read by Gemini (sent to Google)"
        else:
            note = f"PDF, {n} page{'s' if n != 1 else ''}, read on your PC"
    elif ext in (".docx", ".docm"):
        text, note = read_docx(data), "Word document, read on your PC"
    elif ext in (".pptx", ".pptm"):
        text, note = read_pptx(data), "PowerPoint, read on your PC"
    elif ext in (".xlsx", ".xlsm"):
        text, note = read_xlsx(data), "Excel workbook, read on your PC"
    elif ext in IMAGE_TYPES:
        text = ask_gemini(T, config, data, IMAGE_TYPES[ext], name, scanned=False)
        note = "picture, described by Gemini (sent to Google)"
    else:
        text, note = read_text(data), "text file"
    text = text.strip()
    if not text:
        raise ExtractError(f"{name} has no text the console can read.")
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "\n\n[The rest of this file was cut to keep the question a manageable size.]"
        note += ", cut to fit"
    return {"text": text, "note": note}
