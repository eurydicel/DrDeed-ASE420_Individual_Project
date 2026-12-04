# DrDeed-ASE420_Individual_Project

## Purpose
Surveyors spend a lot of time drawing recorded deeds which adds unnecessary work to a time sensitive process.

## Solution
Utilize OCR and LLMs to interpret and create intelliCAD drawings.

## Implementation
The initial Python implementation is in the [Code](./Code) folder. It accepts
plain legal-description text or supported documents for local Qwen3 parsing
through Ollama, checks straight-line traverse closure, and exports DXF files
with ezdxf. OCR is implemented through PDF text extraction, DOC/DOCX extraction,
Tesseract image/PDF OCR, and an optional cloud endpoint. Complete circular
curve calls are included in geometry and DXF export; incomplete calls are
marked for review. See [Code/README.md](./Code/README.md) for setup,
architecture, and limitations.

https://nku.instructure.com/courses/91834/pages/individual-project-page-of-eurydice-lunnemann

## Basic setup

### Prerequisites

- Python
- [Ollama](https://ollama.com/download) with the `qwen3:8b` model
- For scanned image/PDF OCR, Tesseract on `PATH`; scanned PDFs also need
  PyMuPDF. Legacy `.doc` files require LibreOffice (`soffice`).

### Install and run (PowerShell)

From the repository root:

```powershell
python -m pip install -r Code\requirements.txt
ollama pull qwen3:8b
python Code\run_app.py
```

Make sure Ollama is running before processing a survey. The application accepts
pasted legal text or PDF, DOC/DOCX, PNG, JPEG, and TIFF files.

### Run tests

```powershell
$env:PYTHONPATH = "Code"
python -m unittest discover -s Code\tests -v
```

## Project deliverables

- [User Manual (Marp source)](./Documents/User-Manual.md) · [PDF](./Documents/User-Manual.pdf)
- [Architecture & Design (Marp source)](./Architecture/Architecture-Design.md) · [PDF](./Architecture/Architecture-Design.pdf)
- [GitHub Pages website source](./Website) · [Published website](https://eurydicel.github.io/DrDeed-ASE420_Individual_Project/)
- [Application code](./Code) · [Tests](./Code/tests)
