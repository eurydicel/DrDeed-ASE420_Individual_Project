# Python implementation

This implementation provides a document-or-text-to-DXF workflow:

1. Qwen3 parses pasted legal-description text into structured calls through a
   local Ollama server.
2. The application service converts calls to coordinates and evaluates closure.
3. If the requested closure threshold is missed, it asks the model for one
   source-grounded correction and checks again.
4. A complete DXF is exported when the closure threshold is met. If calls are
   skipped, a partial DXF is exported with those calls marked for review.
5. PDF, DOC/DOCX, and image documents can be converted to text before parsing.

This is a development prototype, not a survey certification or recordability
check. Confirm tolerance and interpretation rules with the project’s
surveying professionals.

## Run the application

Install [Ollama](https://ollama.com/download), then download the model:

```powershell
ollama pull qwen3:8b
```

From the repository root, install the Python dependency and launch the desktop
UI:

```powershell
.\.venv\Scripts\python.exe -m pip install -r Code\requirements.txt
.\.venv\Scripts\python.exe Code\run_app.py
```

Ollama must be running locally and the `qwen3:8b` model must be available.
This local setup does not require a hosted API key. The UI accepts a PDF,
DOC/DOCX, PNG, JPEG, or TIFF document, or pasted plain text, plus starting
easting/northing coordinates, a minimum precision denominator, and an output DXF
path. Model calls run in a background thread so the interface remains responsive
while Ollama works. The document tab accepts drag-and-drop for supported files;
image files display a thumbnail preview before processing.

For image OCR or scanned PDF OCR, install the Tesseract executable and ensure
`tesseract` is available on `PATH`. Scanned PDF support also requires the
`PyMuPDF` package in `requirements.txt`. A custom cloud OCR endpoint is optional:
set `DRDEED_OCR_ENDPOINT` and optionally `DRDEED_OCR_API_KEY`. The endpoint
receives JSON containing `file_name`, `file_type`, and base64 `content_base64`,
and should return JSON with `text`, `confidence`, and `page_count`.

## Architecture

- `drdeed/domain/models.py` contains domain models, including legal quadrant DMS
  bearings and curve-call fields.
- `drdeed/contracts/interfaces.py` defines Python `Protocol` service contracts
  for parsing, feedback, geometry, CAD, document ingestion, and OCR boundaries.
- `drdeed/application/parsing.py` contains a source-grounded parser for complete
  word-quadrant DMS line calls, plus the Qwen3 parser, prompt builder, and
  one-retry feedback path. The conventional parser is preferred when every
  course has a complete bearing and one stated feet distance; unsupported,
  curve, or ambiguous text is sent to Qwen3 instead.
- `drdeed/infrastructure/llm/ollama_client.py` calls Ollama's local chat
  endpoint using a JSON schema for structured output.
- `drdeed/infrastructure/ocr.py` implements document ingestion, PDF and Word
  text extraction, Tesseract OCR, image deskewing, OCR quality evaluation,
  adaptive retry, and an optional cloud OCR endpoint.
- `drdeed/application/service.py` orchestrates parsing, coordinate calculation,
  closure validation, optional correction, and DXF export.
- `drdeed/geometry/calculator.py` calculates line and curve endpoints;
  `drdeed/geometry/validation.py` computes closure error and precision ratio.
- `drdeed/infrastructure/cad/export.py` delegates DXF work through a CAD export
  service, drawer, layer manager, and annotation renderer.
- `drdeed/bootstrap.py` is the composition root that wires concrete
  infrastructure services to application contracts.
- `drdeed/ui/window.py` provides a themed ttkbootstrap desktop interface and
  depends on the injected application service; `run_app.py` builds the service
  and launches the UI.

The validation interface accepts a point of beginning because closure
calculation requires coordinates; the UML signature omits that parameter.
Curves with radius, arc length, chord bearing, chord distance, and direction
are included in coordinate and closure calculations and exported as bulged DXF
polyline segments. Curves with incomplete or inconsistent values, and calls
with other missing or invalid required data, are marked as skipped. Closure is
reported as unavailable for a partial traverse; geometry after a skipped call
may be offset because the missing course cannot be positioned.

## Conventions and limitations

- Bearings use quadrant degrees-minutes-seconds notation, such as
  `N12°30'15"E`. Parsed seconds are retained. Coordinate math converts bearings
  to floating-point azimuths; bearings calculated from closure vectors are
  rounded to the nearest whole second.
- Distances and coordinates are unit-agnostic. The caller must use one
  consistent unit for the traverse and point of beginning.
- Closure precision is perimeter divided by closure error. A threshold of
  `5000` means a requested minimum ratio of `1:5000`; the application does not
  assert that this threshold is appropriate for a particular jurisdiction or
  firm.
- The DXF exporter uses easting as X and northing as Y. Drawing units remain
  unspecified.
- The model is asked not to infer omitted values or force closure, but LLM
  output still requires human review against the source text.
- Structured Qwen3 bearings use separate compass-direction and numeric DMS
  fields rather than a single formatted string. This avoids losing the final
  East/West direction to quote escaping in model-generated bearing strings.

## Run tests

From the repository root:

```powershell
$env:PYTHONPATH = "Code"
.\.venv\Scripts\python.exe -m unittest discover -s Code\tests -v
```

The suite is organized so each testing level is explicit:

- Unit: domain models and validation in `tests/test_unit_domain.py`.
- Integration: parser, geometry, closure, and DXF components wired together in
  `tests/test_integration_application.py`.
- Regression: fixed edge cases and known failure modes in
  `tests/test_regression_cases.py`.
- Acceptance: end-user workflows for producing a reopenable closed-survey DXF
  in `tests/test_acceptance_workflow.py`.

The existing workflow and CAD test modules are also included in the unittest
discovery command. No Ollama server or external model is required for these
tests; conventional parser fixtures avoid network and model dependencies.
