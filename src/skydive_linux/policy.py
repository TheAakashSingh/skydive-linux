"""Conservative default-deny policy for capabilities planned beyond V1."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Policy:
    """No shell execution, desktop input, or file modification is enabled in V1."""
    allow_shell: bool = False
    allow_file_writes: bool = False
    allow_desktop_input: bool = False

    def require(self, capability: str) -> None:
        allowed = {"shell": self.allow_shell, "file_writes": self.allow_file_writes, "desktop_input": self.allow_desktop_input}
        if capability not in allowed:
            raise ValueError(f"Unknown capability: {capability}")
        if not allowed[capability]:
            raise PermissionError(f"Capability '{capability}' is disabled by the default safety policy")
