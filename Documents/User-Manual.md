---
marp: true
theme: default
size: 16:9
paginate: true
style: |
  section { font-size: 24px; line-height: 1.25; }
  section table { font-size: 0.78em; }
  section pre { font-size: 0.78em; }
---

# DrDeed User Manual

## From legal description to reviewable DXF

ASE 420 Individual Project

---

# What DrDeed does

DrDeed turns legal-description text or a supported document into a survey
traverse and CAD-compatible DXF.

- Extracts text, parses calls, calculates coordinates, and checks closure.
- Keeps skipped or uncertain calls visible for review.
- **Drafting aid only:** not survey certification or a substitute for a
  licensed surveyor.

---

# Before you start

- Install Python and [Ollama](https://ollama.com/download).
- Download the default local model:

  ```powershell
  ollama pull qwen3:8b
  ```

- For image or scanned-PDF OCR, install Tesseract and add `tesseract` to `PATH`.
- Scanned PDFs also require PyMuPDF. Legacy `.doc` files require LibreOffice
  (`soffice`).

---

# Install and launch

From the repository root, install project packages:

```powershell
python -m pip install -r Code\requirements.txt
```

Keep Ollama running, then launch DrDeed:

```powershell
python Code\run_app.py
```

With the project's virtual environment, use
`.\.venv\Scripts\python.exe` instead of `python`.

---

# Choose a source

### Upload a document

Browse or drop one **PDF, DOC/DOCX, PNG, JPEG, or TIFF** file. Image files show
a preview.

### Paste text

Paste the legal description in the **Paste text** tab. This avoids OCR when
you already have readable text.

Keep the original source available: OCR and language-model output can be wrong.

---

# Enter settings

- **Point of beginning:** enter easting and northing. Defaults are zero.
- **Precision denominator:** `5000` requests at least `1:5000`; enter a finite,
  positive number.
- **DXF output:** choose a save path; default is `traverse.dxf`.

Use one consistent unit for coordinates and distances. DXF X is easting and Y
is northing; the file does not specify drawing units.

---

# Process a traverse

1. Select the source; enter the point of beginning and precision threshold.
2. Choose the output path and click **Process survey**.
3. Review the call count, closure, precision, corrections, and source excerpts.
4. Compare every parsed call with the original description before using the DXF.

If a complete traverse misses the threshold, DrDeed makes **one** source-grounded
correction attempt. It never forces closure.

---

# Read the result

| Result | What it means |
|---|---|
| **Passed** | Precision meets the threshold; a DXF is available. |
| **Review** | Precision is below threshold; no DXF is written. |
| **Not evaluated** | A call was skipped, so closure cannot be calculated. |
| **Skipped call** | Missing or invalid details need source review. |

A partial DXF may still be created for skipped calls. Its markers identify
uncertain courses; positions after a skipped call may be offset.

---

# Calls and curves

- Conventional parsing supports complete quadrant DMS bearings with a feet
  distance, e.g. `N12°30'15"E, 100 feet`.
- Other text and curve descriptions use local Qwen3 parsing.
- A complete curve needs **radius, arc length, chord bearing, chord distance,
  and direction**.
- Incomplete or inconsistent calls are marked for review, not silently filled.

---

# Troubleshooting

- **Model unavailable:** start Ollama and check `ollama list` for `qwen3:8b`.
- **Image OCR fails:** check Tesseract is on `PATH`.
- **Scanned PDF OCR fails:** install PyMuPDF and Tesseract.
- **`.doc` extraction fails:** install LibreOffice and ensure `soffice` is on
  `PATH`.
- **No DXF:** inspect skipped calls or the closure threshold and source values.

---

# Privacy and professional review

- Qwen3 parsing uses local Ollama by default.
- If `DRDEED_OCR_ENDPOINT` is configured, document bytes are sent to that
  endpoint. Check its privacy terms before processing sensitive files.
- Verify extracted text, calls, coordinates, units, threshold, and the DXF in
  appropriate CAD software.
- DrDeed does not provide legal, engineering, or survey certification.

[Project repository](https://github.com/eurydicel/DrDeed-ASE420_Individual_Project)
