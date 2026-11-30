import unittest

from drdeed import (
    Bearing,
    CallTypeEnum,
    Distance,
    ParsedCall,
    Point2D,
    StandardTraverseCalculator,
    TraverseModel,
)


class RegressionTests(unittest.TestCase):
    def test_skipped_middle_call_does_not_move_downstream_geometry(
        self,
    ) -> None:
        # Regression: a missing course previously shifted the point of
        # beginning or following valid segment.
        traverse = TraverseModel(
            calls=(
                ParsedCall(
                    1,
                    Bearing.from_quadrant_text("N90°00'00\"E"),
                    Distance(10),
                ),
                ParsedCall(2, None, None, raw_text="unclear course"),
                ParsedCall(
                    3,
                    Bearing.from_quadrant_text("N0°00'00\"E"),
                    Distance(20),
                ),
            )
        )

        points = StandardTraverseCalculator().compute_coordinates(
            traverse,
            Point2D(100, 200),
        )

        self.assertEqual(points, [
            Point2D(100, 200),
            Point2D(110, 200),
            Point2D(110, 200),
            Point2D(110, 220),
        ])

    def test_seemingly_complete_curve_still_skips_without_direction(
        self,
    ) -> None:
        curve = ParsedCall(
            sequence_index=1,
            bearing=None,
            distance=None,
            raw_text="curve without direction",
            call_type=CallTypeEnum.CURVE,
            radius=Distance(100),
            arc_length=Distance(157.079632679),
            chord_bearing=Bearing.from_quadrant_text("N90°00'00\"E"),
            chord_distance=Distance(141.421356237),
            curve_direction=None,
        )

        self.assertIn("curve direction", curve.get_skip_reason())


if __name__ == "__main__":
    unittest.main()
