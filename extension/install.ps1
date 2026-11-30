# Convenience installer for Windows. It does everything Chrome lets a
# script do (open the right page, put the folder path on your clipboard)
# and stops exactly where Chrome requires a human click: enabling
# Developer mode and choosing "Load unpacked" are deliberately not
# automated here -- Chrome doesn't allow a script to do that silently,
# on purpose, and this tool respects that boundary.

$ErrorActionPreference = "Stop"
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "yt-dub extension folder: $Dir"

try {
    Set-Clipboard -Value $Dir
    Write-Host "(path copied to clipboard)"
} catch {
    Write-Host "(could not copy to clipboard automatically)"
}

$chromeCandidates = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LocalAppData\Google\Chrome\Application\chrome.exe"
)
$chromePath = $chromeCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($chromePath) {
    Start-Process -FilePath $chromePath -ArgumentList "chrome://extensions"
} else {
    Write-Host "Could not find chrome.exe automatically -- open Chrome yourself"
    Write-Host "and go to chrome://extensions."
}

Write-Host ""
Write-Host "Next steps (Chrome requires these to be done by hand -- no script"
Write-Host "can click them for you, by design, for your own security):"
Write-Host ""
Write-Host "  1. In the chrome://extensions tab that just opened, turn on"
Write-Host "     'Developer mode' (top-right toggle)."
Write-Host "  2. Click 'Load unpacked'."
Write-Host "  3. Paste this folder path (it's on your clipboard, if that worked):"
Write-Host ""
Write-Host "     $Dir"
Write-Host ""
Write-Host "Once loaded, open a YouTube tab and press Ctrl+Shift+Y to open"
Write-Host "the yt-dub popup."
