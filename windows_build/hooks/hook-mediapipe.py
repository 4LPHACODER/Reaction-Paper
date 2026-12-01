"""PyInstaller hook: ensure MediaPipe Tasks vision modules are collected."""

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

datas, binaries, hiddenimports = collect_all("mediapipe")
hiddenimports += collect_submodules("mediapipe.tasks")
datas += collect_data_files("mediapipe")
