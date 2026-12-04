---
marp: true
theme: default
size: 16:9
paginate: true
---

# DrDeed User Manual

## Turn a legal description into a reviewable DXF

ASE 420 Individual Project

---

# What DrDeed does

DrDeed reads pasted legal-description text or a supported document, interprets
ordered survey calls, calculates traverse coordinates, checks closure, and can
export a CAD-compatible DXF.

- Use the desktop application on Windows with Python and Ollama installed.
- The default parser uses a local Qwen3 model; complete, supported line calls
  can be parsed without a model request.
- PDF, Word, and image documents can be read through text extraction or OCR.
- Treat every parsed call and drawing as a draft for professional review.

> DrDeed does not certify a survey, validate recordability, or replace a
> licensed surveyor's judgment.

---

# Install and launch

## One-time setup

1. Install Python and [Ollama](https://ollama.com/download).
2. In a terminal, download the configured model:

   ```powershell
   ollama pull qwen3:8b
   ```

3. From the repository root, install the project dependencies:

   ```powershell
   python -m pip install -r Code\requirements.txt
   ```

4. For scanned images or scanned PDFs, install the Tesseract OCR application
   and make `tesseract` available on `PATH`.

## Start the application

Keep Ollama running, then launch from the repository root:

```powershell
python Code\run_app.py
```

If you use the project's virtual environment, replace `python` with
`.\.venv\Scripts\python.exe`.

---

# Choose and prepare a source

Select one of the source tabs:

### Upload document

Browse or drop one PDF, DOC/DOCX, PNG, JPEG, or TIFF file. Image files show a
preview. A scanned PDF needs PyMuPDF and Tesseract; a legacy `.doc` file needs
LibreOffice's `soffice` command.

### Paste text

Paste the legal description directly into the text area. Text is best when
already available and avoids document OCR.

### Keep the original nearby

Use the source text to verify every bearing, distance, curve, and point of
beginning. OCR and language-model output may misread source material.

---

# Set survey and output options

- **Point of beginning — easting/northing:** coordinates for the start point.
  Defaults are zero. Use the same unit as every call distance.
- **Minimum precision denominator:** the required closure ratio denominator;
  for example, `5000` means at least `1:5000`. It must be finite and positive.
- **DXF output:** choose where the drawing will be saved. The default is
  `traverse.dxf` in the current working directory.

The application writes easting to DXF X and northing to Y. It does not assign
DXF drawing units, so confirm the intended units in your CAD software.

---

# Process a traverse

1. Select a source and enter the point of beginning, threshold, and output path.
2. Choose **Process survey**. A progress indicator appears while work runs in
   the background.
3. Review the call count, closure, precision ratio, correction count, and
   per-call table.
4. Compare the parsed calls and their source excerpts with the original
   description before using the drawing.

For a complete traverse that misses the threshold, DrDeed asks the parser for
one source-grounded correction. It does not force the traverse to close. If
closure still fails, no DXF is written.

---

# Understand the results

| Result | Meaning |
|---|---|
| **Closure: Passed** | The calculated precision ratio meets the requested threshold; a DXF is available. |
| **Closure: Review** | The ratio misses the threshold; inspect the source and parsed calls. No DXF is written. |
| **Closure: Not evaluated** | One or more calls were skipped, so a valid closure result is unavailable. |
| **Skipped call** | Required or consistent values were missing or invalid. The DXF may mark the call for review. |
| **Corrections** | Number of parser feedback attempts; at most one. A correction is not proof of correctness. |

A partial DXF may be produced when calls are skipped. The path after a skipped
call may be offset because the missing course cannot be positioned. The drawing
marks skipped calls and warns that later positions may be offset.

---

# Supported calls and troubleshooting

- Bearings use quadrant degrees-minutes-seconds, such as `N12°30'15"E`.
- The conventional no-model parser supports complete word-quadrant bearings
  with one stated feet distance per line call. Curves and other or ambiguous
  descriptions are sent to Qwen3.
- Complete circular curves require radius, arc length, chord bearing, chord
  distance, and direction. Incomplete or inconsistent calls are skipped.
- Distances and coordinates are unit-agnostic: use one consistent unit.

### If processing fails

- Confirm Ollama is running and `qwen3:8b` is available.
- For scanned sources, confirm Tesseract is on `PATH`; for scanned PDFs, confirm
  PyMuPDF is installed.
- For `.doc`, confirm LibreOffice is installed and `soffice` is available.
- Check that the selected file, numeric inputs, and output folder are valid.
- If OCR or parsing is uncertain, paste corrected text and compare every call
  with the source.

---

# Privacy and professional review

The default Qwen3 parsing runs through the local Ollama service. If you
configure `DRDEED_OCR_ENDPOINT`, document bytes are sent to that endpoint for
OCR; review that service's privacy and data-handling terms before use.

Always verify extracted text, interpreted calls, coordinates, closure
threshold, units, and DXF in appropriate CAD software. Do not rely on DrDeed
for legal, engineering, or survey certification.

**Project code and setup:** [GitHub repository](https://github.com/eurydicel/DrDeed-ASE420_Individual_Project)
