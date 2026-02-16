"""Playwright-backed browser tools for navigating and interacting with web pages.

Provides a managed async browser context and LangChain tools for:
- URL navigation
- Text extraction
- Link discovery
- Element clicking (for dynamic/SPA pages)
- Waiting for dynamic content
- Accessibility-tree page snapshots
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any

from langchain_core.tools import tool
from playwright.async_api import Browser, BrowserContext, Page, async_playwright

# ---------------------------------------------------------------------------
# Singleton browser management
# ---------------------------------------------------------------------------

_browser: Browser | None = None
_context: BrowserContext | None = None
_page: Page | None = None

MAX_TEXT_LENGTH = 20_000  # truncate long pages to stay within LLM context


async def _get_page() -> Page:
    """Return the singleton Playwright page, launching the browser if needed."""
    global _browser, _context, _page
    if _page is None or _page.is_closed():
        pw = await async_playwright().start()
        _browser = await pw.chromium.launch(headless=True)
        _context = await _browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        _page = await _context.new_page()
    return _page


async def close_browser() -> None:
    """Gracefully shut down the browser (call when the agent is done)."""
    global _browser, _context, _page
    if _context:
        await _context.close()
    if _browser:
        await _browser.close()
    _browser = _context = _page = None


def _truncate(text: str) -> str:
    """Truncate text to MAX_TEXT_LENGTH, appending a notice if clipped."""
    if len(text) <= MAX_TEXT_LENGTH:
        return text
    return text[:MAX_TEXT_LENGTH] + "\n\n... [TRUNCATED — page text exceeds limit]"


# ---------------------------------------------------------------------------
# LangChain Tools
# ---------------------------------------------------------------------------


@tool
async def navigate_to_url(url: str) -> str:
    """Navigate the browser to a URL. Returns the page title and a preview of visible text.

    Args:
        url: The full URL to navigate to.
    """
    page = await _get_page()
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        # Give JS-heavy pages a moment to render
        await page.wait_for_timeout(2000)
    except Exception as e:
        return f"ERROR navigating to {url}: {e}"

    title = await page.title()
    text = await page.inner_text("body")
    preview = _truncate(text.strip())
    return f"Page title: {title}\n\nPage text:\n{preview}"


@tool
async def extract_page_text() -> str:
    """Extract all visible text from the current page.

    Returns the full body text of the page (truncated if very long).
    """
    page = await _get_page()
    try:
        text = await page.inner_text("body")
        return _truncate(text.strip())
    except Exception as e:
        return f"ERROR extracting text: {e}"


@tool
async def get_page_links(selector: str = "a") -> str:
    """Get all links matching a CSS selector on the current page.

    Args:
        selector: CSS selector for link elements (default: 'a').

    Returns a list of links with their text and href, formatted as text.
    """
    page = await _get_page()
    try:
        links = await page.eval_on_selector_all(
            selector,
            """elements => elements.map(el => ({
                text: (el.innerText || el.textContent || '').trim().substring(0, 120),
                href: el.href || ''
            })).filter(l => l.href && l.text)""",
        )
        if not links:
            return "No links found matching the selector."

        # Cap at 100 links to avoid huge context
        lines = [f"- [{l['text']}]({l['href']})" for l in links[:100]]
        result = f"Found {len(links)} links (showing up to 100):\n" + "\n".join(lines)
        return result
    except Exception as e:
        return f"ERROR getting links: {e}"


@tool
async def click_element(selector: str) -> str:
    """Click an element on the page by CSS selector and return the updated page text.

    Use this for expanding course details, navigating tabs, opening modals, etc.

    Args:
        selector: CSS selector of the element to click (e.g. 'button.expand', 'a[href*=\"course\"]').
    """
    page = await _get_page()
    try:
        await page.click(selector, timeout=10_000)
        # Wait for any navigation or DOM update
        await page.wait_for_timeout(2000)
        text = await page.inner_text("body")
        return f"Clicked '{selector}'. Updated page text:\n{_truncate(text.strip())}"
    except Exception as e:
        return f"ERROR clicking '{selector}': {e}"


@tool
async def wait_for_content(selector: str, timeout_ms: int = 5000) -> str:
    """Wait for a specific element to appear on the page (useful after clicks on dynamic sites).

    Args:
        selector: CSS selector to wait for.
        timeout_ms: Maximum time to wait in milliseconds (default 5000).
    """
    page = await _get_page()
    try:
        await page.wait_for_selector(selector, timeout=timeout_ms)
        element = await page.query_selector(selector)
        if element:
            text = await element.inner_text()
            return f"Element '{selector}' appeared. Content:\n{_truncate(text.strip())}"
        return f"Element '{selector}' appeared but has no text content."
    except Exception as e:
        return f"Timeout or error waiting for '{selector}': {e}"


@tool
async def get_page_snapshot() -> str:
    """Get an accessibility-tree snapshot of the current page.

    This provides a structured view of page elements (headings, links, buttons,
    etc.) which is useful for understanding page layout and finding the right
    selectors to click.
    """
    page = await _get_page()
    try:
        snapshot = await page.accessibility.snapshot()
        if not snapshot:
            return "Could not generate accessibility snapshot."

        lines: list[str] = []

        def _walk(node: dict[str, Any], depth: int = 0) -> None:
            role = node.get("role", "")
            name = node.get("name", "")
            indent = "  " * depth
            if name:
                lines.append(f"{indent}[{role}] {name}")
            for child in node.get("children", []):
                _walk(child, depth + 1)

        _walk(snapshot)
        result = "\n".join(lines[:500])  # Cap lines for context window
        return f"Page snapshot ({len(lines)} elements, showing up to 500):\n{result}"
    except Exception as e:
        return f"ERROR generating snapshot: {e}"
