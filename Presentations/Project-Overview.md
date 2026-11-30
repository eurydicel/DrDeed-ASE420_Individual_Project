---
marp: true
theme: default
paginate: true
---

# DrDeed

## From Legal Description to CAD Drawing

ASE 420 Individual Project

---

# The Problem

- Surveyors translate written deed descriptions into boundary drawings.
- Reconstructing bearings, distances, and curves by hand takes time and can
  introduce transcription errors.
- Document descriptions may be embedded in PDFs, Word documents, or images,
  making the information harder to work with.

## The opportunity

Reduce repetitive drafting work while keeping the source description and
uncertain calls visible for human review.

---

# What DrDeed Does

DrDeed turns legal-description text or supported documents into a survey
traverse and a CAD-compatible DXF drawing.

- Extracts text from PDF, DOC/DOCX, and image sources.
- Parses calls with a local Qwen3 model through Ollama when needed.
- Calculates line and supported circular-curve geometry.
- Checks traverse closure against a requested precision threshold.
- Exports DXF; incomplete calls are marked for review rather than silently
  treated as complete.

**Prototype:** output supports drafting workflows; it is not survey
certification or a recordability check.

---

# From Source to Drawing

**Legal text / document** → **Text extraction** → **Call parsing** →
**Coordinates & closure check** → **DXF export**

- Conventional complete word-bearing calls can be parsed without a model.
- Unclear or unsupported text can be sent to local Qwen3.
- If closure misses the threshold, the app requests one source-grounded
  correction and checks again.
- If a call is incomplete, the partial drawing marks it for human review.

---

# Software Design

| Pattern | Where it appears | Purpose |
|---|---|---|
| **Mediator-style orchestration** | `SurveyProcessingApplicationService` | Coordinates parsing, geometry, closure feedback, and export through service contracts. |
| **Strategy / registry** | OCR extractors and `TextExtractorRegistry` | Supports multiple document extraction approaches behind a common interface. |
| **Dependency injection** | `create_application_service` composition root | Wires concrete services together while keeping the application service testable. |
| **Ports and adapters** | Protocols in `contracts/interfaces.py` | Keeps application logic independent of infrastructure details. |

The application service provides mediator-like coordination; it is not a
standalone GoF Mediator object.

---

# Implementation & Test Size

## 2,601
Python implementation physical lines

## 1,112
Python test physical lines

- 21 implementation Python files and 7 test files.
- Counts include blank lines and comments; tests are excluded from the
  implementation total.
- **43 tests currently pass**, covering unit, integration, regression,
  acceptance, and existing workflow cases.

---

# Weekly Progress

_Fill in one row each week._

| Week / dates | Goal | Completed / evidence | Blockers / next step |
|---|---|---|---|
| __________ | __________________ | __________________________ | __________________ |
| __________ | __________________ | __________________________ | __________________ |
| __________ | __________________ | __________________________ | __________________ |
| __________ | __________________ | __________________________ | __________________ |

---

# Demo

<!-- Add or embed the project demonstration video on this slide. -->

