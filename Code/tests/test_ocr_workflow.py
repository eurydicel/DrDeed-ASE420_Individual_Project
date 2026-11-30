from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from docx import Document as DocxDocument
from pypdf import PdfWriter

from drdeed import (
    AdaptiveOcrRetryPolicy,
    Bearing,
    CadExportConfig,
    DefaultDocumentIngestionService,
    Distance,
    Document,
    FileTypeEnum,
    OcrResult,
    ParsedCall,
    PdfTextExtractor,
    Point2D,
    SurveyFeedbackService,
    SurveyLexiconQualityEvaluator,
    TextExtractorRegistry,
    TraverseModel,
    WordDocumentExtractor,
)
from drdeed.application.service import SurveyProcessingApplicationService
from drdeed.geometry.calculator import StandardTraverseCalculator
from drdeed.geometry.validation import SurveyClosureValidator
from drdeed.infrastructure.ocr import OcrExtractionService, ImageDeskewPreProcessor
from drdeed.application.parsing import SurveyParsingService


class FakeParser:
    def parse(self, raw_text: str):
        return TraverseModel(
            calls=(
                ParsedCall(1, Bearing.from_quadrant_text("N90°00'00\"E"), Distance(100)),
                ParsedCall(2, Bearing.from_quadrant_text("N0°00'00\"E"), Distance(50)),
                ParsedCall(3, Bearing.from_quadrant_text("N90°00'00\"W"), Distance(100)),
                ParsedCall(4, Bearing.from_quadrant_text("S0°00'00\"E"), Distance(50)),
            )
        )

    def retry_with_feedback(self, raw_text, feedback):
        raise AssertionError("Not used in OCR extraction test.")


class OcrWorkflowTests(unittest.TestCase):
    def test_ingestion_detects_supported_document_types(self) -> None:
        ingestion = DefaultDocumentIngestionService()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "survey.PDF"
            path.write_bytes(b"%PDF-test")
            document = ingestion.ingest(str(path))

        self.assertEqual(document.file_type, FileTypeEnum.PDF)
        self.assertEqual(document.file_path, str(path.resolve()))
        self.assertEqual(document.raw_bytes, b"%PDF-test")

    def test_ingestion_rejects_missing_and_unsupported_files(self) -> None:
        ingestion = DefaultDocumentIngestionService()
        with tempfile.TemporaryDirectory() as directory:
            unsupported = Path(directory) / "survey.txt"
            unsupported.write_text("plain text")
            with self.assertRaises(ValueError):
                ingestion.ingest(str(unsupported))
            with self.assertRaises(FileNotFoundError):
                ingestion.ingest(str(Path(directory) / "missing.pdf"))

    def test_docx_extractor_reads_paragraph_and_table_text(self) -> None:
        docx = DocxDocument()
        docx.add_paragraph("North 12 degrees East, 100 feet")
        table = docx.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "South 10 degrees West"
        buffer = BytesIO()
        docx.save(buffer)
        document = Document("survey.docx", FileTypeEnum.DOCX, buffer.getvalue())

        result = WordDocumentExtractor().extract_text(document)

        self.assertIn("North 12 degrees East", result.extracted_text)
        self.assertIn("South 10 degrees West", result.extracted_text)
        self.assertEqual(result.page_count, 1)

    def test_pdf_text_extractor_reads_text_pages(self) -> None:
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        buffer = BytesIO()
        writer.write(buffer)
        document = Document("survey.pdf", FileTypeEnum.PDF, buffer.getvalue())

        result = PdfTextExtractor().extract_text(document)

        self.assertEqual(result.page_count, 1)
        self.assertIsInstance(result.extracted_text, str)

    def test_quality_evaluator_counts_survey_terms_and_bearing_text(self) -> None:
        result = OcrResult(
            'North 12°30\'15" East, 100 feet; then South 10°00\'00" West',
            1,
            0.9,
        )

        quality = SurveyLexiconQualityEvaluator().evaluate(result)

        self.assertGreater(quality.regex_hit_count, 0)
        self.assertGreater(quality.domain_lexicon_score, 0)
        self.assertGreater(quality.overall_score, 0.5)

    def test_registry_and_extraction_service_retry_supported_extractors(self) -> None:
        class LowConfidenceExtractor:
            def supports(self, doc: Document) -> bool:
                return True

            def extract_text(self, doc: Document) -> OcrResult:
                return OcrResult("unreadable", 1, 0.1)

        registry = TextExtractorRegistry()
        registry.register_extractor(LowConfidenceExtractor())
        service = OcrExtractionService(
            registry,
            ImageDeskewPreProcessor(),
            SurveyLexiconQualityEvaluator(),
            AdaptiveOcrRetryPolicy(retry_threshold=0.55, max_attempts=1),
        )
        document = Document("survey.pdf", FileTypeEnum.PDF, b"%PDF")

        result = service.extract(document)

        self.assertEqual(result.extracted_text, "unreadable")

    def test_application_service_accepts_an_ingested_document(self) -> None:
        class FakeExtraction:
            def extract(self, doc: Document) -> OcrResult:
                return OcrResult("N90°00'00\"E 100 feet", 1, 1.0)

        class NotUsedExporter:
            def generate_dxf_file(self, points, traverse, config):
                return str(config.output_file_path)

        service = SurveyProcessingApplicationService(
            FakeParser(),
            StandardTraverseCalculator(),
            SurveyClosureValidator(StandardTraverseCalculator()),
            NotUsedExporter(),
            SurveyFeedbackService(),
            extraction_service=FakeExtraction(),
        )
        document = Document("survey.pdf", FileTypeEnum.PDF, b"%PDF")

        result = service.process_survey_document(
            document,
            Point2D(0, 0),
            5000,
            CadExportConfig(Path("unused.dxf")),
        )

        self.assertEqual(len(result.traverse.calls), 4)


if __name__ == "__main__":
    unittest.main()
