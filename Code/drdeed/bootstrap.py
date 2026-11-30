"""Composition root for the desktop application's concrete services."""

from .application.parsing import (
    LlmSurveyParser,
    ParsingRecoveryService,
    SurveyFeedbackService,
    SurveyParsingService,
    SystemSurveyPrompter,
)
from .application.service import SurveyProcessingApplicationService
from .geometry.calculator import StandardTraverseCalculator
from .geometry.validation import SurveyClosureValidator
from .infrastructure.cad.export import (
    CadExportService,
    EzdxfCadDrawer,
    StandardCadLayerManager,
    SurveyAnnotationRenderer,
)
from .infrastructure.llm.ollama_client import OllamaChatClient
from .infrastructure.ocr import (
    AdaptiveOcrRetryPolicy,
    CloudOcrAdapter,
    DefaultDocumentIngestionService,
    ImageDeskewPreProcessor,
    OcrExtractionService,
    PdfTextExtractor,
    SurveyLexiconQualityEvaluator,
    TesseractOcrAdapter,
    TextExtractorRegistry,
    WordDocumentExtractor,
)


def create_application_service(
    model_name: str = "qwen3:8b",
) -> SurveyProcessingApplicationService:
    prompter = SystemSurveyPrompter()
    parser = LlmSurveyParser(OllamaChatClient(model_name), prompter)
    recovery = ParsingRecoveryService(parser, prompter)

    ingestion = DefaultDocumentIngestionService()
    registry = TextExtractorRegistry()
    registry.register_extractor(WordDocumentExtractor())
    registry.register_extractor(PdfTextExtractor())
    registry.register_extractor(TesseractOcrAdapter())
    registry.register_extractor(CloudOcrAdapter())
    extraction = OcrExtractionService(
        registry=registry,
        pre_processor=ImageDeskewPreProcessor(),
        quality_evaluator=SurveyLexiconQualityEvaluator(),
        retry_policy=AdaptiveOcrRetryPolicy(),
    )
    calculator = StandardTraverseCalculator()
    layer_manager = StandardCadLayerManager()
    annotation_renderer = SurveyAnnotationRenderer(layer_manager)
    drawer = EzdxfCadDrawer(layer_manager, annotation_renderer)

    return SurveyProcessingApplicationService(
        parsing_service=SurveyParsingService(parser, recovery),
        calculator=calculator,
        validation_service=SurveyClosureValidator(calculator),
        export_service=CadExportService(drawer),
        feedback_service=SurveyFeedbackService(),
        ingestion_service=ingestion,
        extraction_service=extraction,
    )
