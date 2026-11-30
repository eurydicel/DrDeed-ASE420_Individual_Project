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
| **Mediator orchestration** | `SurveyProcessingApplicationService` | Coordinates parsing, geometry, closure feedback, and export through service contracts. |
| **Strategy** | OCR extractors and `TextExtractorRegistry` | Supports multiple document extraction approaches behind a common interface. |

---

# Burndown

## 2,601
Python implementation physical lines

## 1,112
Python test physical lines

- 21 implementation Python files and 7 test files.
- 100% features and requirements added
- **All 43 tests currently pass**, covering unit, integration, regression,
  acceptance, and existing workflow cases.

---

# Weekly Progress


| Week | Completed | Blockers |
|---|---|---|
| 10 | sprint 2 planning | uncertainties about what to add |
| 11 | began adding OCR | bad OCR inferences (i.e. E = £) |
| 12 | finished adding OCR | lack of drawing flexibility |
| 13 | polishing repository | n/a |

---

# Demo

[Demo Link](https://drive.google.com/file/d/1o2ISn4yR4FGAP4UabPj4uVDi0QZ6WSio/view?usp=sharing)