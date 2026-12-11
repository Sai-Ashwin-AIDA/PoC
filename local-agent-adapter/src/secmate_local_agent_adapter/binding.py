"""Native binding seam. All factories are trusted owner code, never wire input."""

from typing import Callable, Protocol

from .contracts import Answer, Evidence, Metadata, Result


class NativeTurn(Protocol):
    session_id: str

    async def invoke(self, message: str) -> Result:
        """Exactly one fresh single-turn invocation; genuine native result only."""

    async def close(self) -> None:
        """Close owned provider/resources; must not imply rollback of effects."""


class Binding(Protocol):
    def metadata(self, instance_id: str) -> Metadata: ...

    def empty_evidence(self) -> Evidence: ...

    async def prepare(self, observe: Callable[[Evidence], None]) -> NativeTurn: ...
