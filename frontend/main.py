"""PyWebview application bootstrap."""
from pathlib import Path

import webview

from ui.state.store import AppState


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    html_path = base_dir / "ui" / "index.html"
    if not html_path.exists():
        raise FileNotFoundError(f"Missing frontend bundle at {html_path}")

    state = AppState()
    window = webview.create_window("Corporate Chat", html_path.as_uri(), js_api=state)
    webview.start(debug=True)


if __name__ == "__main__":
    main()
