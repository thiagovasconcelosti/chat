"""Media controls component builder."""
from dataclasses import dataclass


@dataclass
class MediaState:
    microphone_enabled: bool = False
    camera_enabled: bool = False
    screen_share_enabled: bool = False


def render_controls(state: MediaState) -> str:
    mic_class = "active" if state.microphone_enabled else ""
    cam_class = "active" if state.camera_enabled else ""
    screen_class = "active" if state.screen_share_enabled else ""
    return (
        "<div class='media-controls'>"
        f"<button class='mic {mic_class}'>Mic</button>"
        f"<button class='cam {cam_class}'>Cam</button>"
        f"<button class='screen {screen_class}'>Share</button>"
        "</div>"
    )
