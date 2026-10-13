"""Feeds the debug viewer from a running pipeline."""

from __future__ import annotations

from collections import deque

from .. import messages as copy
from ..landmarks.types import Frame, ImageArray
from ..viewer import TRACE_POINTS, ViewState, render_view, show
from .pipeline import EdgePipeline
from .sources import SourceKind


class ClosureHistory:
    """The last few seconds of eye closure, drawn as a line under the camera view."""

    def __init__(self, size: int = TRACE_POINTS) -> None:
        self._values: deque[float | None] = deque(maxlen=size)

    def add(self, value: float | None) -> tuple[float | None, ...]:
        self._values.append(value)
        return tuple(self._values)


class ViewBridge:
    def __init__(self, pipeline: EdgePipeline, source: SourceKind) -> None:
        self._pipeline = pipeline
        self._history = ClosureHistory()
        self._source = copy.SYNTHETIC_SOURCE if source == SourceKind.SYNTHETIC else copy.CAMERA_SOURCE
        identity = pipeline.identity
        self._title = f"{copy.PRODUCT}   {identity.truck_id}   {identity.device_id}   {identity.operator_id or ''}"

    def render(self, frame: Frame) -> ImageArray:
        pipeline = self._pipeline
        tick = pipeline.last_tick
        history = self._history.add(None if tick is None else tick.closure)
        position = pipeline.position
        zone = pipeline.config.site.zone(pipeline.zone_id) if pipeline.zone_id else None
        return render_view(
            ViewState(
                state=pipeline.state,
                source_label=self._source,
                title=self._title,
                image=frame.image,
                keypoints=pipeline.last_keypoints,
                ear=None if tick is None else tick.ear,
                open_ear=pipeline.baseline.open_ear,
                closure=None if tick is None else tick.closure,
                perclos=None if tick is None else tick.perclos,
                blinks_per_min=0.0 if tick is None else tick.blinks_per_min,
                slow_blinks=0 if tick is None else tick.slow_blinks,
                yawns=0 if tick is None else tick.yawns,
                pitch_rel=None if tick is None else tick.pitch_rel,
                yaw_rel=None if tick is None else tick.yaw_rel,
                speed_kmh=None if position is None else position.speed_kmh,
                zone=None if zone is None else zone.name,
                outbox_depth=pipeline.outbox.depth(),
                conditions=tuple(pipeline.last_conditions),
                closure_trace=history,
                objects=frame.objects,
            )
        )

    def on_frame(self, frame: Frame) -> None:
        show(self.render(frame))

    @staticmethod
    def show(image: ImageArray) -> bool:
        return show(image)
