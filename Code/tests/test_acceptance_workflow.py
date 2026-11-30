import tempfile
import unittest
from pathlib import Path

import ezdxf

from drdeed import (
    CadExportConfig,
    CadExportService,
    EzdxfCadDrawer,
    LlmSurveyParser,
    Point2D,
    StandardCadLayerManager,
    StandardTraverseCalculator,
    SurveyAnnotationRenderer,
    SurveyClosureValidator,
    SurveyFeedbackService,
    SurveyProcessingApplicationService,
)


class FailingChatClient:
    def complete(self, *args, **kwargs):
        raise AssertionError("Acceptance fixture must use conventional parsing.")


class AcceptanceWorkflowTests(unittest.TestCase):
    def test_surveyor_can_create_a_reopenable_closed_traverse_dxf(self) -> None:
        calculator = StandardTraverseCalculator()
        layer_manager = StandardCadLayerManager()
        exporter = CadExportService(
            EzdxfCadDrawer(
                layer_manager,
                SurveyAnnotationRenderer(layer_manager),
            )
        )
        application = SurveyProcessingApplicationService(
            parsing_service=LlmSurveyParser(FailingChatClient()),
            calculator=calculator,
            validation_service=SurveyClosureValidator(calculator),
            export_service=exporter,
            feedback_service=SurveyFeedbackService(),
        )
        source_text = (
            "N90°00'00\"E 100 feet; "
            "N0°00'00\"E 50 feet; "
            "N90°00'00\"W 100 feet; "
            "S0°00'00\"E 50 feet"
        )

        with tempfile.TemporaryDirectory() as directory:
            dxf_path = Path(directory) / "closed-survey.dxf"
            result = application.process_survey_text(
                source_text,
                Point2D(0, 0),
                5000,
                CadExportConfig(dxf_path),
            )

            self.assertTrue(result.closure_report.is_acceptable())
            self.assertEqual(result.output_file_path, str(dxf_path))
            reopened = ezdxf.readfile(dxf_path)
            polylines = list(reopened.modelspace().query("LWPOLYLINE"))
            self.assertEqual(len(polylines), 1)
            self.assertEqual(len(polylines[0].get_points("xy")), 5)


if __name__ == "__main__":
    unittest.main()
