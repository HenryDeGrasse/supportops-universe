import shutil
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from supportops.config import settings
from supportops.runner.schema import Action, Observation, app_surface_from_url


class BrowserSession:
    def __init__(self, episode_dir: Path) -> None:
        self.episode_dir = episode_dir
        self._playwright = sync_playwright().start()
        self.browser = self._playwright.chromium.launch(headless=True)
        video_dir = self.episode_dir / "videos"
        video_dir.mkdir(parents=True, exist_ok=True)
        self.context = self.browser.new_context(
            viewport={"width": 1280, "height": 900},
            record_video_dir=str(video_dir),
            record_video_size={"width": 1280, "height": 900},
        )
        self.context.tracing.start(screenshots=True, snapshots=True, sources=True)
        self.page = self.context.new_page()
        self._closed = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        trace_path = self.episode_dir / "browser_trace.zip"
        video = self.page.video
        try:
            self.context.tracing.stop(path=str(trace_path))
        finally:
            self.context.close()
            if video is not None:
                video_path = Path(video.path())
                if video_path.exists():
                    shutil.copyfile(video_path, self.episode_dir / "browser_video.webm")
            self.browser.close()
            self._playwright.stop()

    def goto_start(self, start_url: str) -> None:
        url = start_url if start_url.startswith("http") else f"{settings.web_base}{start_url}"
        self.page.goto(url, wait_until="networkidle")

    def observe(self, step: int) -> Observation:
        screenshot_path = self.episode_dir / "screenshots" / f"step_{step:03d}.png"
        screenshot_path.parent.mkdir(exist_ok=True)
        self.page.screenshot(path=str(screenshot_path), full_page=True)
        text = self.page.locator("body").inner_text(timeout=3000)
        elements = self.collect_interactive_elements()
        return Observation(
            step=step,
            url=self.page.url,
            app_surface=app_surface_from_url(self.page.url),
            text=text,
            elements=elements,
            screenshot_path=str(screenshot_path),
        )

    def collect_interactive_elements(self) -> list[dict[str, str]]:
        return self.page.locator(
            "a, button, input, textarea, select, [data-testid]"
        ).evaluate_all(
            """elements => elements.slice(0, 120).map((element) => ({
                tag: element.tagName.toLowerCase(),
                testid: element.getAttribute('data-testid') || '',
                text: (element.innerText || element.getAttribute('aria-label') || element.getAttribute('placeholder') || element.value || '').slice(0, 120),
                href: element.getAttribute('href') || '',
                name: element.getAttribute('name') || '',
                type: element.getAttribute('type') || ''
            }))"""
        )

    def execute(self, action: Action) -> None:
        self.execute_action(action.type, action.target, action.value, action.payload)

    def execute_action(self, action_type: str, target: str | None = None, value: str | None = None, payload: dict | None = None) -> None:
        page = self.page
        payload = payload or {}
        validation_error = validate_browser_action(action_type, target)
        if validation_error:
            raise ValueError(validation_error)
        normalized_target = normalize_target(target)
        if action_type == "click" and normalized_target:
            page.locator(normalized_target).first.click(timeout=5000)
            page.wait_for_load_state("networkidle", timeout=5000)
        elif action_type == "type" and normalized_target:
            locator = page.locator(normalized_target).first
            locator.fill(value or "", timeout=5000)
        elif action_type == "select" and normalized_target:
            page.locator(normalized_target).first.select_option(value or "", timeout=5000)
        elif action_type == "press" and target:
            page.keyboard.press(target)
        elif action_type == "navigate" and target:
            url = resolve_navigation_url(target)
            page.goto(url, wait_until="networkidle")
        elif action_type == "wait":
            page.wait_for_timeout(int(payload.get("ms", 1000)))


def normalize_target(target: str | None) -> str | None:
    if not target:
        return None
    stripped = target.strip()
    stripped = stripped.replace("[testid=", "[data-testid=")
    if stripped.startswith("data-testid="):
        stripped = stripped.split("=", 1)[1].strip().strip('"').strip("'")
    if stripped.startswith("[") or stripped.startswith("#") or stripped.startswith("."):
        return stripped
    if stripped.startswith(("text=", "role=", "css=", "xpath=")):
        return stripped
    if " " not in stripped and all(char.isalnum() or char in "_:-" for char in stripped):
        return f'[data-testid="{stripped}"]'
    return stripped


def validate_browser_action(action_type: str, target: str | None) -> str | None:
    if action_type in {"click", "type", "select", "press", "navigate"} and not (target or "").strip():
        return f"Browser action '{action_type}' requires a target"
    if action_type not in {"click", "type", "select", "press", "navigate", "wait"}:
        return f"Unsupported browser action: {action_type}"
    if action_type == "navigate" and target:
        try:
            resolve_navigation_url(target)
        except ValueError as exc:
            return str(exc)
    return None


def resolve_navigation_url(target: str) -> str:
    stripped = target.strip()
    if not stripped:
        raise ValueError("Navigation target must not be empty")
    if stripped.startswith("/"):
        return f"{settings.web_base}{stripped}"
    parsed = urlparse(stripped)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Navigation target must be a local path or absolute HTTP(S) URL")
    app_origin = urlparse(settings.web_base)
    if (parsed.scheme, parsed.netloc) != (app_origin.scheme, app_origin.netloc):
        raise ValueError("Navigation target must stay within SUPPORTOPS_WEB_BASE")
    return stripped
