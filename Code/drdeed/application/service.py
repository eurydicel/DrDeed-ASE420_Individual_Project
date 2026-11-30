"""Application workflow for parsing, closure checking, and DXF export.""" #orchestrator

import math

from ..contracts.interfaces import (
    ICadExportService,
    IDocumentIngestionService,
    IOcrExtractionService,
    ISurveyFeedbackService,
    ITraverseCalculator,
    ITraverseValidationService,
    ISurveyParsingService,
)
from ..domain.models import (
    CadExportConfig,
    ClosureReport,
    Document,
    Point2D,
    SurveyProcessingResult,
    TraverseModel,
)


class SurveyProcessingApplicationService: #orchestrate the process
    def __init__( 
        self,
        parsing_service: ISurveyParsingService,
        calculator: ITraverseCalculator,
        validation_service: ITraverseValidationService,
        export_service: ICadExportService,
        feedback_service: ISurveyFeedbackService,
        ingestion_service: IDocumentIngestionService | None = None,
        extraction_service: IOcrExtractionService | None = None,
    ) -> None:
        self._parsing_service = parsing_service
        self._calculator = calculator
        self._validation_service = validation_service
        self._export_service = export_service
        self._feedback_service = feedback_service
        self._ingestion_service = ingestion_service
        self._extraction_service = extraction_service

    def process_survey_document(
        self,
        doc: Document,
        pob: Point2D,
        min_precision_threshold: float,
        export_config: CadExportConfig,
    ) -> SurveyProcessingResult:
        if self._extraction_service is None:
            raise ValueError("An OCR extraction service is not configured.")
        ocr_result = self._extraction_service.extract(doc)
        return self.process_survey_text(
            ocr_result.extracted_text,
            pob,
            min_precision_threshold,
            export_config,
        )

    def process_survey_document_path(
        self,
        file_path: str,
        pob: Point2D,
        min_precision_threshold: float,
        export_config: CadExportConfig,
    ) -> SurveyProcessingResult:
        if self._ingestion_service is None:
            raise ValueError("A document ingestion service is not configured.")
        doc = self._ingestion_service.ingest(file_path)
        if self._extraction_service is None:
            raise ValueError("An OCR extraction service is not configured.")
        ocr_result = self._extraction_service.extract(doc)
        return self.process_survey_text(
            ocr_result.extracted_text,
            pob,
            min_precision_threshold,
            export_config,
        )

    def process_survey_text( #the workflow
        self,
        raw_text: str,
        pob: Point2D,
        min_precision_threshold: float,
        export_config: CadExportConfig,
    ) -> SurveyProcessingResult:
        if not raw_text.strip(): #validate user inputs
            raise ValueError("Legal-description text must not be empty.")
        if (
            not math.isfinite(min_precision_threshold)
            or min_precision_threshold <= 0
        ):
            raise ValueError("Minimum precision threshold must be finite and positive.")

        traverse = self._parsing_service.parse(raw_text) #parse using classes in parsing.py
        correction_attempts = 0

        if self._has_skipped_calls(traverse):
            points = self._calculator.compute_coordinates(traverse, pob)
            report = None
        else:
            points, report = self._calculate_and_validate(
                traverse,
                pob,
                min_precision_threshold,
            )
            if not report.is_acceptable(): #try to correct
                feedback = self._feedback_service.generate_feedback(traverse, report)
                traverse = self._parsing_service.retry_with_feedback(raw_text, feedback)
                correction_attempts = 1
                if self._has_skipped_calls(traverse):
                    points = self._calculator.compute_coordinates(traverse, pob)
                    report = None
                else:
                    points, report = self._calculate_and_validate(
                        traverse,
                        pob,
                        min_precision_threshold,
                    )

        output_path = None
        if report is None or report.is_acceptable():
            output_path = self._export_service.generate_dxf_file(
                points,
                traverse,
                export_config,
            )

        return SurveyProcessingResult(
            traverse=traverse,
            closure_report=report,
            points=tuple(points),
            output_file_path=output_path,
            correction_attempts=correction_attempts,
        )

    @staticmethod
    def _has_skipped_calls(traverse: TraverseModel) -> bool:
        return any(call.is_skipped() for call in traverse.calls)

    def _calculate_and_validate( #get the closure
        self,
        traverse: TraverseModel,
        pob: Point2D,
        min_precision_threshold: float,
    ) -> tuple[list[Point2D], ClosureReport]:
        points = self._calculator.compute_coordinates(traverse, pob)
        report = self._validation_service.evaluate_closure(
            traverse,
            pob,
            min_precision_threshold,
        )
        return points, report
