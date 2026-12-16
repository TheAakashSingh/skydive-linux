import pytest
from skydive_linux.desktop_runtime.accessibility import (
    DesktopBackendUnavailable, observe_accessibility,
)

def test_accessibility_bounds_are_validated():
    with pytest.raises(ValueError):
        observe_accessibility(max_nodes=0)
    with pytest.raises(ValueError):
        observe_accessibility(max_depth=99)
