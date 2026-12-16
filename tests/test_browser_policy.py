import pytest
from skydive_linux.browser.controller import BrowserPolicy

def test_browser_policy_allows_exact_and_subdomains():
    policy = BrowserPolicy(("example.com",))
    assert policy.validate_url("https://example.com/docs") == "https://example.com/docs"
    assert policy.validate_url("https://docs.example.com") == "https://docs.example.com"

@pytest.mark.parametrize("url", [
    "javascript:alert(1)", "file:///etc/passwd", "https://user:pass@example.com",
    "https://example.com:8443", "https://evil-example.com",
])
def test_browser_policy_rejects_unsafe_urls(url):
    policy = BrowserPolicy(("example.com",))
    with pytest.raises((ValueError, PermissionError)):
        policy.validate_url(url)

def test_localhost_requires_explicit_policy():
    with pytest.raises(PermissionError):
        BrowserPolicy(("example.com",)).validate_url("http://127.0.0.1:3000")
    assert BrowserPolicy((), allow_localhost=True).validate_url("http://127.0.0.1:3000")
