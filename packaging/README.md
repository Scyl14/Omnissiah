# Packaging

Simple packaging scripts using PyInstaller.

## Windows
```powershell
.\packaging\build_windows.ps1
```
Output: `dist/AgenticHostScanner.exe`

## Linux
```bash
chmod +x packaging/build_linux.sh
./packaging/build_linux.sh
```
Output: `dist/AgenticHostScanner`

## Notes
- The executable still requires Ollama and the detection tools (ClamAV, YARA, OSQuery) to be available on the system or in the tools directory.
- For a fully self-contained installer, combine the PyInstaller binary with the installer scripts.
- Zimmerman tools are downloaded on-demand at runtime and are not included in the package.
