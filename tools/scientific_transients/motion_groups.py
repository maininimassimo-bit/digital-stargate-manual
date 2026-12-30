"""Exploratory five-epoch grouping. Retain every hypothesis for review."""

from dataclasses import dataclass
from math import dist, fsum, isfinite


@dataclass(frozen=True)
class TrackGroup:
    representative: str
    members: tuple[str, ...]
    neighbors: tuple[str, ...]

    @property
    def needs_review(self):
        return len(self.members) > 1 or bool(self.neighbors)


def _track(points):
    if type(points) is not tuple or len(points) != 5:
        raise ValueError("FIVE_EPOCHS")
    for point in points:
        if type(point) is not tuple or len(point) != 2 or not all(
            type(x) in (float, int) and abs(x) <= 1e7 and isfinite(x)
            for x in point
        ):
            raise ValueError("COORDINATES")
    return points


def group_tracks(rows):
    """Group (id, points) in a shared tangent plane in arcseconds.

    Inputs must refer to identical epochs in chronological order. Grouping
    is descriptive only. Never remove a detection or infer object identity.
    """
    if type(rows) not in (tuple, list) or len(rows) > 512:
        raise ValueError("TRACK_LIMIT")
    tracks = {}
    for row in rows:
        if type(row) is not tuple or len(row) != 2:
            raise ValueError("TRACK")
        key, points = row
        if type(key) is not str or not 1 <= len(key) <= 128 or key in tracks:
            raise ValueError("IDENTITY")
        tracks[key] = _track(points)

    distances = {key: {key: 0.0} for key in tracks}
    groups = []
    for key in sorted(tracks, key=lambda k: (tracks[k], k)):
        options = []
        for index, group in enumerate(groups):
            for other in group:
                gap = max(map(dist, tracks[key], tracks[other]))
                distances[key][other] = distances[other][key] = gap
            diameter = max(distances[key][k] for k in group)
            if diameter <= 1.0:
                options.append((diameter, index))
        if options:
            groups[min(options)[1]].append(key)
        else:
            groups.append([key])

    result = []
    for group in groups:
        members = set(group)
        best = min(group, key=lambda k: fsum(distances[k][j] for j in group))
        adjacent = {j for k in group for j, d in distances[k].items()
                    if j not in members and d <= 1.0}
        result.append(TrackGroup(best, tuple(group), tuple(sorted(adjacent))))
    return tuple(result)
