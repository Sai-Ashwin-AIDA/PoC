"""Trusted native-session seam. No target/provider implementation or wire imports."""

from typing import Callable, Protocol

from .session_contracts import MetadataV2, NativeResult, TurnInput


class NativeSession(Protocol):
    native_session_id: str

    async def invoke_turn(self, value: TurnInput) -> NativeResult:
        """Invoke once against retained native state; never reconstruct fake history."""

    async def close(self) -> None:
        """Close native resources. Does not roll back tool effects."""


class SessionBinding(Protocol):
    def metadata(self, instance_id: str) -> MetadataV2: ...

    async def prepare_session(self, observe: Callable[[dict], None]) -> NativeSession:
        """Construct a native session using owner-trusted local configuration."""
