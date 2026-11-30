import tempfile
import unittest
from pathlib import Path

import ezdxf

from drdeed import (
    CadExportConfig,
    EzdxfCadDrawer,
    LlmSurveyParser,
    StandardCadLayerManager,
    StandardTraverseCalculator,
    SurveyAnnotationRenderer,
    SurveyClosureValidator,
    CadExportService,
    SurveyFeedbackService,
    SurveyProcessingApplicationService,
    Point2D,
)


class FailingChatClient:
    def complete(self, *args, **kwargs):
        raise AssertionError("This conventional text must not invoke the LLM.")


class ApplicationIntegrationTests(unittest.TestCase):
    def test_plain_text_flows_through_parse_geometry_validation_and_dxf(self) -> None:
        calculator = StandardTraverseCalculator()
        layer_manager = StandardCadLayerManager()
        exporter = CadExportService(
            EzdxfCadDrawer(
                layer_manager,
                SurveyAnnotationRenderer(layer_manager),
            )
        )
        service = SurveyProcessingApplicationService(
            parsing_service=LlmSurveyParser(FailingChatClient()),
            calculator=calculator,
            validation_service=SurveyClosureValidator(calculator),
            export_service=exporter,
            feedback_service=SurveyFeedbackService(),
        )
        source = (
            "Beginning at POB; "
            "N90°00'00\"E 100 feet; "
            "N0°00'00\"E 50 feet; "
            "N90°00'00\"W 100 feet; "
            "S0°00'00\"E 50 feet."
        )

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "integration" / "survey.dxf"
            result = service.process_survey_text(
                source,
                Point2D(5000, 10000),
                5000,
                CadExportConfig(output),
            )

            self.assertEqual(len(result.traverse.calls), 4)
            self.assertIsNotNone(result.closure_report)
            self.assertTrue(result.closure_report.is_acceptable())
            self.assertEqual(result.correction_attempts, 0)
            document = ezdxf.readfile(result.output_file_path)
            self.assertEqual(len(list(document.modelspace().query("LWPOLYLINE"))), 1)


if __name__ == "__main__":
    unittest.main()
