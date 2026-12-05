class KillSwitch:
    def __init__(self, is_active: bool) -> None:
        self._is_active = is_active

    @property
    def is_active(self) -> bool:
        return self._is_active

    def activate(self) -> None:
        self._is_active = True

    def deactivate(self) -> None:
        self._is_active = False
