param(
    [switch]$InstallFrontend
)

Write-Host "Setting up Python backend environment..."
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install fastapi uvicorn[standard] sqlalchemy[asyncio] aiosqlite pydantic pydantic-settings PyJWT bcrypt httpx websockets pytest

if ($InstallFrontend) {
    Write-Host "Ensure pywebview dependencies are available."
    pip install pywebview requests
}
