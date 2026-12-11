"""Event-loop serialized owner actions. State commits precede admission changes."""

import asyncio
from concurrent.futures import TimeoutError as FutureTimeout

from .artifacts import StartupConfirmation, configuration_fingerprint
from .contracts import canonical, digest
from .owner_channel import OwnerChannel
from .startup_state import StateError


class OwnerControl:
    def __init__(self, storage, state, manifest_hash, install, disable):
        self.storage, self.state, self.manifest_hash = storage, state, manifest_hash
        self.install, self.disable = install, disable
        self.channel = None
        self.loop = None

    async def start(self):
        self.loop = asyncio.get_running_loop()
        self.storage.acquire()
        try:
            self.disable()
            self.state = self.storage.disabled(self.state)
            self.channel = OwnerChannel(self.storage.directory, self.dispatch)
            self.channel.start()
        except BaseException:
            self.disable()
            self.storage.close()
            raise

    def dispatch(self, request):
        future = asyncio.run_coroutine_threadsafe(self.apply(request), self.loop)
        try:
            return future.result(timeout=2)
        except FutureTimeout:
            future.cancel()
            raise TimeoutError() from None

    async def apply(self, request):
        if type(request) is not dict:
            raise StateError()
        operation = request.get("operation")
        if operation in {"CHALLENGE", "MANIFEST", "DISABLE"} and set(request) != {"operation"}:
            raise StateError()
        if operation == "CHALLENGE":
            return self.state.model_dump(mode="json")
        if operation == "MANIFEST":
            return {"sha256":self.manifest_hash}
        if operation == "DISABLE":
            self.disable()  # Remain disabled even if the write subsequently fails.
            self.state = self.storage.disabled(self.state)
            return {"ok":True}
        if operation == "ACKNOWLEDGE" and set(request) == {"operation", "confirmation"}:
            confirmation = StartupConfirmation.model_validate(request["confirmation"])
            if confirmation.binding_manifest_sha256 != self.manifest_hash:
                raise StateError()
            # OwnerLocalState verifies instance/generation/config/agent equality.
            self.state = self.storage.confirm(self.state, confirmation)
            self.install(confirmation)
            return {"ok":True}
        raise StateError()

    def healthy(self):
        if not (self.channel and self.channel.thread and self.channel.thread.is_alive()):
            return False
        try:
            return canonical(self.storage.read())==canonical(self.state)
        except StateError:
            return False

    def admission_valid(self,metadata):
        confirmation = self.state.confirmation
        if not self.healthy() or confirmation is None:
            return False
        expected = configuration_fingerprint(agent_id=metadata.agent_id,
            binding_manifest_sha256=metadata.binding_manifest_sha256,
            adapter_version=metadata.adapter_version,binding_version=metadata.binding_version,
            limits=metadata.limits,configuration_generation_id=self.state.configuration_generation_id)
        return bool(metadata.agent_id==self.state.agent_id and metadata.adapter_instance_id==self.state.adapter_instance_id
            and metadata.binding_manifest_sha256==self.manifest_hash and expected==self.state.configuration_fingerprint)

    async def close(self):
        self.disable()
        try:
            if self.channel:
                # Do not block the event loop while a queued owner action settles.
                await asyncio.to_thread(self.channel.close)
        finally:
            self.storage.close()
