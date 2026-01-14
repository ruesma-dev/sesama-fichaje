# application/pipelines/pipeline.py
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, Iterable, TypeVar

T = TypeVar("T")


class PipelineStep(ABC, Generic[T]):
    @abstractmethod
    def run(self, ctx: T) -> T:
        raise NotImplementedError


class Pipeline(Generic[T]):
    def __init__(self, steps: Iterable[PipelineStep[T]]) -> None:
        self._steps = list(steps)

    def run(self, ctx: T) -> T:
        for step in self._steps:
            ctx = step.run(ctx)
        return ctx
