"""Coordinate calculation for line and circular-curve survey traverses."""

import math

from ..contracts.interfaces import ITraverseCalculator
from ..domain.models import Point2D, TraverseModel


class CurveCalculationNotSupportedError(NotImplementedError):
    """Compatibility exception; incomplete curve calls are skipped."""


class StandardTraverseCalculator(ITraverseCalculator):
    def compute_coordinates(
        self,
        traverse: TraverseModel, #essentially a list of line calls
        pob: Point2D,
    ) -> list[Point2D]:
        """Return the point of beginning followed by each successive endpoint."""
        points = [pob]
        current = pob

        for call in traverse.calls: #loop through each line
            if call.is_skipped():
                points.append(current)
                continue
            if call.is_curve():
                bearing = call.chord_bearing
                distance = call.chord_distance
            else:
                bearing = call.bearing
                distance = call.distance
            if bearing is None or distance is None:
                raise ValueError(
                    f"Call {call.sequence_index} has no skip reason but is incomplete."
                )
            azimuth_radians = math.radians(bearing.azimuth_degrees) #convert to radians
            current = Point2D( #use the fun triangle math to figure out where the next point is
                easting=current.easting + distance.value * math.sin(azimuth_radians),
                northing=current.northing + distance.value * math.cos(azimuth_radians),
            )
            points.append(current)

        return points
