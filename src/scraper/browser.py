"""ブラウザベースのページ.fetcher"""

from __future__ import annotations

from loguru import logger
from playwright.async_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    async_playwright,
)


class BrowserFetcher:
    """PlaywrightのヘッドレスブラウザでページHTMLを取得する"""

    def __init__(self, timeout_ms: int = 30000) -> None:
        self._timeout_ms: int = timeout_ms
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    @property
    def is_running(self) -> bool:
        """ブラウザが起動中かどうかを返す"""
        return self._page is not None

    async def start(self) -> None:
        """ヘッドレスブラウザを起動する"""
        if self._page is not None:
            return

        logger.info("Launching headless Chromium browser")
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        self._context = await self._browser.new_context()
        self._page = await self._context.new_page()
        logger.info("Browser started")

    async def fetch(self, url: str) -> str | None:
        """URLからページのHTMLを取得する"""
        if self._page is None:
            try:
                await self.start()
            except Exception as e:
                logger.error(f"Failed to launch browser: {e}")

        page = self._page
        if page is None:
            logger.error("Browser is not available")
            return None

        try:
            response = await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=self._timeout_ms,
            )
            if response is None or not response.ok:
                status = response.status if response is not None else "none"
                logger.warning(f"HTTP {status} for {url}")
                return None

            return await page.content()
        except Exception as e:
            logger.error(f"Browser fetch failed for {url}: {e}")
            return None

    async def close(self) -> None:
        """ブラウザとPlaywrightを停止する"""
        page = self._page
        context = self._context
        browser = self._browser
        playwright = self._playwright
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None

        if page is not None:
            try:
                await page.close()
            except Exception as e:
                logger.warning(f"Failed to close browser page: {e}")
        if context is not None:
            try:
                await context.close()
            except Exception as e:
                logger.warning(f"Failed to close browser context: {e}")
        if browser is not None:
            try:
                await browser.close()
            except Exception as e:
                logger.warning(f"Failed to close browser: {e}")
        if playwright is not None:
            try:
                await playwright.stop()
            except Exception as e:
                logger.warning(f"Failed to stop Playwright: {e}")
