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

# DrDeed Architecture & Design

## Software design principles in the implementation

ASE 420 Individual Project

---

# System scope

DrDeed is a Python desktop prototype that transforms legal-description text or
documents into traverse geometry and DXF.

- **Input:** pasted text or PDF, Word, and image files.
- **Output:** parsed calls, coordinates, closure report, and DXF when eligible.
- **Integrations:** Ollama/Qwen3, OCR tools, optional cloud OCR, and ezdxf.
- **Boundary:** supports review; does not certify surveys.

---

# Core layers

- **Domain —** survey values, call rules, and results.
  `drdeed/domain/models.py`
- **Application —** use-case orchestration and parsing workflow.
  `drdeed/application/`
- **Contracts —** service boundaries defined as Python `Protocol`s.
  `drdeed/contracts/interfaces.py`

The application depends on domain types and contracts, not concrete external
tools.

---

# Supporting layers

- **Geometry —** coordinate calculation and closure validation.
  `drdeed/geometry/`
- **Infrastructure —** document/OCR, Ollama, and DXF implementations.
  `drdeed/infrastructure/`
- **Presentation —** desktop interface. `drdeed/ui/`
- **Composition root —** creates and injects concrete services.
  `drdeed/bootstrap.py`

---

# Dependency direction

```text
Desktop UI ──> Application ──> Contracts <── Infrastructure adapters
                    │
                    ├──> Domain
                    └──> Geometry

Bootstrap ── creates and injects concrete services ──> Application
```

Contracts keep external implementations replaceable at the application
boundary.

---

# SOLID: SRP, OCP, and LSP

- **Single Responsibility:** OCR quality, retries, geometry, CAD drawing,
  annotations, and file creation have separate collaborators.
- **Open/Closed:** OCR extractors share a contract and are selected through a
  registry; new adapters can extend the set.
- **Liskov Substitution:** protocol-based collaborators are designed to be
  replaceable by conforming implementations.

Protocols do not enforce behavioral compatibility at runtime.

---

# SOLID: ISP and DIP

- **Interface Segregation:** focused protocols separate ingestion, extraction,
  preprocessing, quality, retries, parsing, geometry, and CAD concerns.
- **Dependency Inversion:** application services receive abstractions rather
  than constructing external tools.
- `bootstrap.py` wires the Ollama, OCR, geometry, and CAD implementations.

These principles describe evidenced design choices, not a claim that every
class is perfectly isolated.

---

# Patterns in use

- **Dependency injection / composition root:** collaborators are provided to
  constructors and assembled in `create_application_service`.
- **Strategy and registry:** OCR adapters share `ITextExtractor`; a retry
  policy chooses among supported extractors.
- **Adapter:** Tesseract, cloud OCR, and Ollama are wrapped behind contracts.
- **Delegation / composition:** CAD export delegates drawing, layers, and
  annotation; closure validation reuses the calculator.

---

# Domain and validation practices

- Many domain values are frozen dataclasses, such as `Bearing`, `Distance`,
  and `Point2D`.
- Constructors validate finite coordinates, positive distances, and valid
  quadrant bearings.
- Curves require radius, arc length, chord bearing, chord distance, and
  direction; inconsistent calls have a skip reason.
- Missing data stays explicit. Skipped calls prevent a false closure result.

---

# Use-case workflow

1. Ingest a document and extract its text, or accept pasted text.
2. Parse calls; conventional complete line calls avoid a model request.
3. Calculate coordinates and validate closure when all calls are complete.
4. If closure misses the threshold, request at most one source-grounded retry.
5. Export a passing traverse, or a marked partial DXF when calls were skipped.

A complete traverse that still misses closure is not exported.

---

# Testability

Injected service contracts allow deterministic substitutes in tests.

- **Unit:** domain validation and geometry.
- **Integration:** parsing, closure, and DXF together.
- **Regression:** known edge cases and failures.
- **Acceptance:** end-to-end closed-traverse export.
- **OCR/parsing workflows:** extraction, retries, and structured parsing.

```powershell
$env:PYTHONPATH = "Code"
python -m unittest discover -s Code\tests -v
```

---

# Tradeoffs and limits

- Python protocols are structural contracts, not runtime semantic checks.
- Adding OCR support also requires registering the adapter in the composition
  root.
- OCR and LLM output can be wrong; one correction attempt is not proof.
- DXF units are unspecified, and the user supplies the closure threshold.
- Professional review remains necessary before relying on any drawing.

[Code map and setup](../Code/README.md)
