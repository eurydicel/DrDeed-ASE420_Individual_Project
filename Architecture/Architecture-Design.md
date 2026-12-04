---
marp: true
theme: default
size: 16:9
paginate: true
---

# DrDeed Architecture & Design

## Software design principles evidenced in the implementation

ASE 420 Individual Project

---

# Scope and system context

DrDeed is a Python desktop prototype that transforms legal-description text or
documents into a survey traverse, evaluates closure, and exports DXF.

**Inputs:** pasted text or PDF, DOC/DOCX, PNG, JPEG, and TIFF documents.

**Outputs:** parsed calls and coordinates, a closure report when the traverse
is complete, and a DXF when export conditions permit.

**External boundaries:** local Ollama/Qwen3 for parsing, optional Tesseract and
LibreOffice tools, optional cloud OCR endpoint, and `ezdxf` for CAD output.

This design supports review workflows; it is not a survey-certification
system.

---

# Layered architecture

| Layer | Responsibility | Representative modules |
|---|---|---|
| **Domain** | Survey values, call rules, and result records | `domain/models.py` |
| **Application** | Use-case orchestration and parser workflow | `application/service.py`, `application/parsing.py` |
| **Contracts** | Service boundaries expressed as Python `Protocol`s | `contracts/interfaces.py` |
| **Geometry** | Coordinates and closure calculations | `geometry/calculator.py`, `geometry/validation.py` |
| **Infrastructure** | OCR, model connection, and DXF implementation | `infrastructure/ocr.py`, `infrastructure/llm/`, `infrastructure/cad/` |
| **Presentation/composition** | Desktop UI and concrete object wiring | `ui/window.py`, `bootstrap.py`, `run_app.py` |

The application coordinates the workflow; infrastructure implements
replaceable boundaries; the bootstrap is the composition root.

---

# Dependency direction and workflow

```text
Desktop UI ──> Application service ──> Contracts <── Infrastructure adapters
                       │
                       ├──> Domain models
                       └──> Geometry services

Bootstrap ──creates and injects concrete implementations──> Application
```

For documents, the application ingests and extracts text before processing it.
The core text workflow parses calls, calculates coordinates, checks closure,
and optionally requests one source-grounded parsing correction. A complete
acceptable result is exported; a partial result with skipped calls may be
exported with review markers.

---

# SOLID principles

| Principle | Evidence in DrDeed |
|---|---|
| **Single Responsibility (SRP)** | OCR extraction, quality evaluation, retry policy, geometry, CAD drawing, annotation, and file creation are separate collaborators. The application service owns the end-to-end use case. |
| **Open/Closed (OCP)** | OCR extractors implement a shared contract and are registered in `TextExtractorRegistry`; the OCR workflow can select among supported adapters. |
| **Liskov Substitution (LSP)** | Services consume protocol-typed collaborators, allowing conforming implementations to stand in for one another. Correct behavioral substitutability remains a contract responsibility. |
| **Interface Segregation (ISP)** | Focused protocols separate ingestion, extraction, preprocessing, quality, retries, parsing, geometry, and CAD concerns. |
| **Dependency Inversion (DIP)** | Application and delegation services receive abstractions; `bootstrap.py` wires concrete Ollama, OCR, geometry, and CAD implementations. |

These are evidenced design choices, not a claim that every class is perfectly
isolated or that protocols enforce behavior at runtime.

---

# Additional patterns and principles

- **Separation of concerns / layered design:** domain, use-case, geometry,
  infrastructure, and UI responsibilities are distinct.
- **Dependency injection and composition root:** constructor-injected
  collaborators are assembled in `create_application_service`.
- **Strategy and registry:** OCR adapters share `ITextExtractor`; a registry
  finds those supporting a document, while a retry policy selects attempts.
- **Adapter:** Tesseract, optional cloud OCR, and Ollama expose external tools
  through application-facing contracts.
- **Delegation and composition:** CAD export delegates drawing, layer setup,
  and annotation; the closure validator reuses the calculator.
- **Value objects and explicit validation:** frozen dataclasses represent many
  domain values; constructors reject invalid bearings, distances, points, and
  configurations.
- **Fail visibly / preserve uncertainty:** invalid or missing calls carry skip
  reasons; skipped calls prevent a misleading closure result.

---

# Key component responsibilities

**`SurveyProcessingApplicationService`** accepts text or documents and
coordinates parse → calculate → validate → feedback retry → export.

**Parsing services** prefer a conventional parser for supported complete
word-quadrant line calls; otherwise, the Qwen3 parser requests structured data.
Parsing recovery is a separate collaborator.

**OCR services** preprocess images, find compatible extractors, evaluate
quality, and apply a bounded retry policy.

**Geometry services** calculate line and curve endpoints and compute
perimeter, closure error, and precision ratio.

**CAD services** separate DXF file creation from drawing, layer naming, and
annotations. Curves are represented as bulged polyline segments.

---

# Data rules and safe failure behavior

- Bearings retain quadrant degrees/minutes/seconds; distances and coordinates
  use one caller-selected, consistent unit.
- Curves require radius, arc length, chord bearing, chord distance, and
  direction. Invalid sweep or inconsistent chord geometry makes a call
  skipped.
- Closure uses total line distance / curve arc length divided by closure error.
  A zero error yields an infinite precision ratio.
- Closure is undefined when any call is skipped. The result uses an absent
  closure report, rather than inventing a passing value.
- A complete traverse that still misses the requested threshold after one
  correction attempt does not produce a DXF.
- A partial DXF marks skipped calls; geometry after a missing course can be
  offset.

---

# Testability and verification

Collaborators injected behind protocols can be substituted with deterministic
test doubles. Tests are organized around:

- **Unit:** domain models and validation rules.
- **Integration:** parser, geometry, closure, and DXF components together.
- **Regression:** known edge cases and failure modes.
- **Acceptance:** end-user closed-traverse-to-DXF workflows.
- **OCR and parsing workflows:** extraction, retry, and structured parsing
  behavior.

Run the suite from the repository root:

```powershell
$env:PYTHONPATH = "Code"
python -m unittest discover -s Code\tests -v
```

The suite does not require a live Ollama server; parsing fixtures are used for
deterministic coverage.

---

# Tradeoffs and limits

- Protocols provide a lightweight structural boundary; they do not enforce
  semantic behavior at runtime.
- The application service intentionally coordinates multiple steps. Keep
  format-specific and external-system behavior in their adapters.
- The OCR retry policy is bounded; its candidate list is configured at
  startup, so adding an adapter also requires registration in `bootstrap.py`.
- LLM and OCR interpretations can be wrong even when structured output passes
  validation. Source-grounded correction is limited to one attempt.
- DXF units are unspecified, and the precision threshold is user-provided;
  professional users must establish appropriate settings and review outputs.

**Code map and setup:** [Code/README.md](../Code/README.md)
