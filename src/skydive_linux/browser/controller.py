"""Opt-in Playwright browser observation with strict navigation allowlists."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

class BrowserUnavailable(RuntimeError):
    """Raised when Playwright or its browser runtime is unavailable."""

@dataclass(frozen=True)
class BrowserPolicy:
    allowed_domains: tuple[str, ...]
    allow_localhost: bool = False
    max_page_chars: int = 20_000

    def __post_init__(self) -> None:
        if not 100 <= self.max_page_chars <= 100_000:
            raise ValueError("max_page_chars must be between 100 and 100000")
        normalized = tuple(domain.strip().lower().rstrip(".") for domain in self.allowed_domains)
        if any(not domain or "/" in domain or ":" in domain for domain in normalized):
            raise ValueError("Allowed domains must be hostnames without paths or ports")
        object.__setattr__(self, "allowed_domains", normalized)

    def validate_url(self, url: str) -> str:
        if not isinstance(url, str) or len(url) > 4096:
            raise ValueError("URL must be a string no longer than 4096 characters")
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Only absolute HTTP(S) URLs are allowed")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("URLs containing embedded credentials are not allowed")
        host = parsed.hostname.encode("idna").decode("ascii").lower().rstrip(".")
        if host in {"localhost", "127.0.0.1", "::1"}:
            if not self.allow_localhost:
                raise PermissionError("Localhost navigation is disabled by browser policy")
            return url
        if parsed.port not in {None, 80, 443}:
            raise PermissionError("Non-standard ports are not allowed by browser policy")
        allowed = any(host == domain or host.endswith("." + domain)
                      for domain in self.allowed_domains)
        if not allowed:
            raise PermissionError(f"Browser navigation to {host!r} is not allowlisted")
        return url

class BrowserController:
    """Isolated browser context. This adapter currently observes pages only."""

    def __init__(self, policy: BrowserPolicy, *, headless: bool = True,
                 navigation_timeout_ms: int = 15_000):
        if not 1000 <= navigation_timeout_ms <= 60_000:
            raise ValueError("navigation_timeout_ms must be between 1000 and 60000")
        self.policy = policy
        self.headless = headless
        self.navigation_timeout_ms = navigation_timeout_ms
        self._playwright: Any = None
        self._browser: Any = None
        self._context: Any = None
        self._page: Any = None

    def __enter__(self) -> "BrowserController":
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise BrowserUnavailable(
                "Install the optional browser extra with 'pip install skydive-linux[browser]' "
                "and install Chromium using 'playwright install chromium'."
            ) from exc
        try:
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(headless=self.headless)
            self._context = self._browser.new_context(
                accept_downloads=False, service_workers="block",
                permissions=[], ignore_https_errors=False,
            )
            self._context.on("page", self._install_request_policy)
            self._page = self._context.new_page()
            self._install_request_policy(self._page)
            return self
        except Exception:
            self.close()
            raise

    def _install_request_policy(self, page: Any) -> None:
        def guard(route: Any) -> None:
            try:
                self.policy.validate_url(route.request.url)
            except (ValueError, PermissionError):
                route.abort()
            else:
                route.continue_()
        page.route("**/*", guard)

    def open(self, url: str, *, confirmed: bool = False) -> dict[str, Any]:
        if not confirmed:
            raise PermissionError("Browser navigation requires explicit confirmation")
        if self._page is None:
            raise RuntimeError("BrowserController must be used as a context manager")
        self.policy.validate_url(url)
        response = self._page.goto(url, wait_until="domcontentloaded",
                                   timeout=self.navigation_timeout_ms)
        final_url = self._page.url
        self.policy.validate_url(final_url)
        title = self._page.title()
        return {"url": final_url, "title": title[:500],
                "status": response.status if response is not None else None}

    def snapshot(self) -> dict[str, Any]:
        if self._page is None:
            raise RuntimeError("BrowserController must be used as a context manager")
        self.policy.validate_url(self._page.url)
        text = self._page.locator("body").inner_text(timeout=5000)
        return {"url": self._page.url, "title": self._page.title(),
                "text": text[:self.policy.max_page_chars],
                "truncated": len(text) > self.policy.max_page_chars}

    def close(self) -> None:
        for resource in (self._context, self._browser, self._playwright):
            if resource is not None:
                try:
                    if resource is self._playwright:
                        resource.stop()
                    else:
                        resource.close()
                except Exception:
                    pass
        self._page = self._context = self._browser = self._playwright = None

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()
