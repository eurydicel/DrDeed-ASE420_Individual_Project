"""Document ingestion and OCR service implementations."""

from __future__ import annotations

import base64
from collections.abc import Sequence
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import cv2
from docx import Document as WordDocument
import numpy as np
from PIL import Image, ImageOps
from pypdf import PdfReader
import pytesseract

from ..contracts.interfaces import (
    IDocumentIngestionService,
    IOcrExtractionService,
    IOcrPreProcessor,
    IOcrQualityEvaluator,
    IOcrRetryPolicy,
    ITextExtractor,
    ITextExtractorRegistry,
)
from ..domain.models import (
    Document,
    FileTypeEnum,
    OcrQualityScore,
    OcrResult,
)


EXTENSIONS = {
    ".pdf": FileTypeEnum.PDF,
    ".png": FileTypeEnum.PNG,
    ".jpg": FileTypeEnum.JPEG,
    ".jpeg": FileTypeEnum.JPEG,
    ".tif": FileTypeEnum.TIFF,
    ".tiff": FileTypeEnum.TIFF,
    ".docx": FileTypeEnum.DOCX,
    ".doc": FileTypeEnum.DOC,
}


class DefaultDocumentIngestionService(IDocumentIngestionService):
    def ingest(self, file_path: str) -> Document:
        path = Path(file_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"Document does not exist: {path}")
        try:
            file_type = EXTENSIONS[path.suffix.lower()]
        except KeyError as error:
            raise ValueError(
                f"Unsupported document type: {path.suffix or '(no extension)'}"
            ) from error
        return Document(
            file_path=str(path.resolve()),
            file_type=file_type,
            raw_bytes=path.read_bytes(),
        )


class TextExtractorRegistry(ITextExtractorRegistry):
    def __init__(self) -> None:
        self._extractors: list[ITextExtractor] = []

    def register_extractor(self, extractor: ITextExtractor) -> None:
        self._extractors.append(extractor)

    def find_supported_extractors(self, doc: Document) -> list[ITextExtractor]:
        return [
            extractor for extractor in self._extractors if extractor.supports(doc)
        ]


class WordDocumentExtractor(ITextExtractor):
    def supports(self, doc: Document) -> bool:
        return doc.file_type in {FileTypeEnum.DOCX, FileTypeEnum.DOC}

    def extract_text(self, doc: Document) -> OcrResult:
        if doc.file_type is FileTypeEnum.DOCX:
            document = WordDocument(BytesIO(doc.raw_bytes))
            paragraphs = [paragraph.text for paragraph in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    paragraphs.append(" ".join(cell.text for cell in row.cells))
            text = "\n".join(paragraph for paragraph in paragraphs if paragraph.strip())
            return OcrResult(text, 1, 1.0 if text.strip() else 0.0)

        if shutil.which("soffice") is None:
            raise RuntimeError(
                "Legacy .doc files require LibreOffice's 'soffice' command."
            )
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.doc"
            source.write_bytes(doc.raw_bytes)
            subprocess.run(
                [
                    "soffice",
                    "--headless",
                    "--convert-to",
                    "txt:Text",
                    "--outdir",
                    directory,
                    str(source),
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
            output = Path(directory) / "source.txt"
            if not output.is_file():
                raise RuntimeError("LibreOffice did not produce text from the .doc file.")
            text = output.read_text(encoding="utf-8", errors="replace")
        return OcrResult(text, 1, 1.0 if text.strip() else 0.0)


class PdfTextExtractor(ITextExtractor):
    def supports(self, doc: Document) -> bool:
        return doc.file_type is FileTypeEnum.PDF

    def extract_text(self, doc: Document) -> OcrResult:
        reader = PdfReader(BytesIO(doc.raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages)
        confidence = 1.0 if text.strip() else 0.0
        return OcrResult(text, len(pages), confidence)


class TesseractOcrAdapter(ITextExtractor):
    def supports(self, doc: Document) -> bool:
        return doc.file_type in {
            FileTypeEnum.PNG,
            FileTypeEnum.JPEG,
            FileTypeEnum.TIFF,
            FileTypeEnum.PDF,
        }

    def extract_text(self, doc: Document) -> OcrResult:
        if doc.file_type is FileTypeEnum.PDF:
            try:
                import fitz
            except ImportError as error:
                raise RuntimeError(
                    "Scanned PDF OCR requires the optional 'PyMuPDF' package."
                ) from error
            pdf = fitz.open(stream=doc.raw_bytes, filetype="pdf")
            texts: list[str] = []
            confidence_values: list[float] = []
            for page in pdf:
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                text, confidence = self._ocr_image(pixmap.tobytes("png"))
                texts.append(text)
                confidence_values.append(confidence)
            return OcrResult(
                "\n".join(texts),
                len(pdf),
                float(np.mean(confidence_values)) if confidence_values else 0.0,
            )

        text, confidence = self._ocr_image(doc.raw_bytes)
        with Image.open(BytesIO(doc.raw_bytes)) as image:
            page_count = getattr(image, "n_frames", 1)
        return OcrResult(text, int(page_count), confidence)

    def get_engine_confidence(self) -> float:
        return getattr(self, "_last_confidence", 0.0)

    def _ocr_image(self, image_bytes: bytes) -> tuple[str, float]:
        with Image.open(BytesIO(image_bytes)) as image:
            rgb = ImageOps.exif_transpose(image).convert("RGB")
        data = pytesseract.image_to_data(
            rgb,
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
        )
        confidences = [
            float(confidence)
            for confidence, word in zip(data["conf"], data["text"], strict=False)
            if word.strip() and float(confidence) >= 0
        ]
        text = pytesseract.image_to_string(rgb, config="--psm 6")
        confidence = sum(confidences) / len(confidences) / 100.0 if confidences else 0.0
        self._last_confidence = confidence
        return text, confidence


class CloudOcrAdapter(ITextExtractor):
    """Generic JSON OCR adapter configured by DRDEED_OCR_ENDPOINT."""

    def __init__(
        self,
        endpoint: str | None = None,
        api_key: str | None = None,
        timeout_seconds: float = 120.0,
    ) -> None:
        self._endpoint = endpoint or os.getenv("DRDEED_OCR_ENDPOINT")
        self._api_key = api_key or os.getenv("DRDEED_OCR_API_KEY")
        self._timeout_seconds = timeout_seconds
        self._last_confidence = 0.0

    def supports(self, doc: Document) -> bool:
        return bool(self._endpoint)

    def extract_text(self, doc: Document) -> OcrResult:
        if not self._endpoint:
            raise RuntimeError(
                "Cloud OCR is not configured. Set DRDEED_OCR_ENDPOINT."
            )
        payload = {
            "file_name": Path(doc.file_path).name,
            "file_type": doc.file_type.value,
            "content_base64": base64.b64encode(doc.raw_bytes).decode("ascii"),
        }
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        request = Request(
            self._endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Cloud OCR returned HTTP {error.code}: {detail}"
            ) from error
        except (URLError, TimeoutError, OSError) as error:
            raise RuntimeError(f"Cloud OCR request failed: {error}") from error

        text = result.get("text")
        if not isinstance(text, str):
            raise RuntimeError("Cloud OCR response did not contain string 'text'.")
        confidence = max(0.0, min(1.0, float(result.get("confidence", 0.0))))
        page_count = max(1, int(result.get("page_count", 1)))
        self._last_confidence = confidence
        return OcrResult(text, page_count, confidence)

    def get_engine_confidence(self) -> float:
        return self._last_confidence


class ImageDeskewPreProcessor(IOcrPreProcessor):
    def process(self, doc: Document) -> Document:
        if doc.file_type not in {
            FileTypeEnum.PNG,
            FileTypeEnum.JPEG,
            FileTypeEnum.TIFF,
        }:
            return doc

        with Image.open(BytesIO(doc.raw_bytes)) as source:
            rgb = ImageOps.exif_transpose(source).convert("RGB")
            open_cv_image = cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)

        gray = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY)
        gray = cv2.bitwise_not(gray)
        threshold = cv2.threshold(
            gray,
            0,
            255,
            cv2.THRESH_BINARY | cv2.THRESH_OTSU,
        )[1]
        coordinates = np.column_stack(np.where(threshold > 0))
        angle = 0.0
        if coordinates.size:
            rectangle = cv2.minAreaRect(coordinates)
            angle = rectangle[-1]
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
        if abs(angle) >= 0.1:
            height, width = open_cv_image.shape[:2]
            center = (width // 2, height // 2)
            matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            open_cv_image = cv2.warpAffine(
                open_cv_image,
                matrix,
                (width, height),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE,
            )

        rgb_output = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2RGB)
        output = BytesIO()
        Image.fromarray(rgb_output).save(output, format="PNG")
        return Document(
            file_path=doc.file_path,
            file_type=doc.file_type,
            raw_bytes=output.getvalue(),
        )


class SurveyLexiconQualityEvaluator(IOcrQualityEvaluator):
    _LEXICON = (
        "north",
        "south",
        "east",
        "west",
        "feet",
        "point",
        "beginning",
        "thence",
        "curve",
        "radius",
        "arc",
        "tangent",
        "chord",
        "section",
    )
    _BEARING_PATTERN = re.compile(
        r"\b(?:north|south|N|S)\s*\d{1,2}\s*[°d]?\s*\d{1,2}\s*['m]?\s*\d{1,2}(?:\.\d+)?\s*[\"s]?\s*(?:east|west|E|W)\b",
        re.IGNORECASE,
    )

    def evaluate(self, result: OcrResult) -> OcrQualityScore:
        lowered = result.extracted_text.lower()
        lexicon_hits = sum(
            1
            for term in self._LEXICON
            if re.search(rf"\b{re.escape(term)}\b", lowered)
        )
        lexicon_score = min(1.0, lexicon_hits / 8.0)
        regex_hit_count = len(self._BEARING_PATTERN.findall(result.extracted_text))
        regex_score = min(1.0, regex_hit_count / 4.0)
        overall = (
            0.45 * result.confidence_score
            + 0.35 * lexicon_score
            + 0.20 * regex_score
        )
        return OcrQualityScore(
            engine_confidence=result.confidence_score,
            domain_lexicon_score=lexicon_score,
            regex_hit_count=regex_hit_count,
            overall_score=overall,
        )


class AdaptiveOcrRetryPolicy(IOcrRetryPolicy):
    def __init__(self, retry_threshold: float = 0.55, max_attempts: int = 3) -> None:
        self._retry_threshold = retry_threshold
        self._max_attempts = max_attempts

    def should_retry(self, score: OcrQualityScore, attempt_count: int) -> bool:
        return (
            attempt_count < self._max_attempts
            and not score.is_acceptable(self._retry_threshold)
        )

    def get_next_extractor(
        self,
        candidates: Sequence[ITextExtractor],
        attempt_count: int,
    ) -> ITextExtractor:
        if not candidates:
            raise RuntimeError("No OCR extractors support this document.")
        return candidates[min(attempt_count, len(candidates) - 1)]


class OcrExtractionService(IOcrExtractionService):
    def __init__(
        self,
        registry: ITextExtractorRegistry,
        pre_processor: IOcrPreProcessor,
        quality_evaluator: IOcrQualityEvaluator,
        retry_policy: IOcrRetryPolicy,
    ) -> None:
        self._registry = registry
        self._pre_processor = pre_processor
        self._quality_evaluator = quality_evaluator
        self._retry_policy = retry_policy

    def extract(self, doc: Document) -> OcrResult:
        processed = self._pre_processor.process(doc)
        candidates = self._registry.find_supported_extractors(processed)
        if not candidates:
            raise RuntimeError(
                f"No text extractor supports {processed.file_type.value} documents."
            )

        attempt_count = 1
        while True:
            extractor = self._retry_policy.get_next_extractor(
                candidates,
                attempt_count - 1,
            )
            result = extractor.extract_text(processed)
            quality = self._quality_evaluator.evaluate(result)
            if not self._retry_policy.should_retry(quality, attempt_count):
                return result
            attempt_count += 1
