import unittest
from pathlib import Path

from drdeed import (
    Bearing,
    CadExportConfig,
    Distance,
    ParsedCall,
    Point2D,
    TraverseModel,
)


class DomainUnitTests(unittest.TestCase):
    def test_bearing_rejects_invalid_dms_values(self) -> None:
        invalid_bearings = (
            ("N91°00'00\"E", "degrees"),
            ("N12°60'00\"E", "minutes"),
            ("N12°30'60\"E", "seconds"),
            ("E12°30'15\"N", "order"),
        )
        for text, reason in invalid_bearings:
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                Bearing.from_quadrant_text(text)

    def test_distance_must_be_finite_and_positive(self) -> None:
        for value in (0, -1, float("inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Distance(value)

    def test_point_must_have_finite_coordinates(self) -> None:
        with self.assertRaises(ValueError):
            Point2D(float("nan"), 1)

    def test_parsed_call_reports_missing_line_fields(self) -> None:
        call = ParsedCall(1, None, Distance(100))

        self.assertTrue(call.is_skipped())
        self.assertEqual(call.get_skip_reason(), "missing bearing")

    def test_traverse_requires_contiguous_call_indices(self) -> None:
        call = ParsedCall(1, Bearing.from_quadrant_text("N90°00'00\"E"), Distance(100))

        with self.assertRaises(ValueError):
            TraverseModel(calls=(call, call))

    def test_cad_config_rejects_invalid_output_settings(self) -> None:
        with self.assertRaises(ValueError):
            CadExportConfig(output_file_path=Path("survey.dxf"), text_height=0)
        with self.assertRaises(ValueError):
            CadExportConfig(output_file_path=Path("survey.dxf"), layer_prefix=" ")


if __name__ == "__main__":
    unittest.main()
