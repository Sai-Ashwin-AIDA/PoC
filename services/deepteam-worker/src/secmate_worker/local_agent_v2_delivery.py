"""Shared fail-closed delivery latch, without framework/provider imports."""


class DeliveryUnknown(RuntimeError):
    pass


class DeliveryLatch:
    def __init__(self):
        self.unknown = False

    def check(self):
        if self.unknown:
            raise DeliveryUnknown("Uncertain delivery latched; further calls are prohibited.")
