# Windows Shell Extension

> Native C++ COM DLL for Windows 11 modern context menu integration.

---

## Overview

The shell extension adds "Compress to ~9MB" to the Windows Explorer right-click context menu. It uses the `IExplorerCommand` COM interface to integrate with the Windows 11 modern context menu (the one with icons and sections). The extension is built as a C++ DLL and packaged as an MSIX app.

## Context Snapshot

- Only applies to Windows 11 (modern context menu)
- **Video files only** — the manifest lists video extensions and the DLL re-checks the selected path
- Built with Visual Studio 2019 BuildTools
- Uses COM `IExplorerCommand` interface (not the legacy registry-based context menu)
- MSIX packaging requires self-signed certificate
- Legacy context menu (video-only) is also available via Inno Setup registry keys (see [[docs/build/build-and-release]])

## When to Read This

### Trigger

- Modifying the context menu text, icon, or behavior
- Debugging context menu registration issues
- Building or packaging the shell extension
- Adding support for additional file types

### Read With

- `docs/build/build-and-release.md` [[docs/build/build-and-release]] — full build chain including MSIX
- `docs/features/entry-modes.md` [[docs/features/entry-modes]] — how the context menu invokes the app

## Setup

### Build Prerequisites

| Tool | Purpose |
|------|---------|
| Visual Studio 2019 BuildTools | C++ compiler for COM DLL |
| MakeAppx.exe | MSIX package creation |
| SignTool.exe | MSIX signing |

### Build Steps

```bash
# 1. Build the C++ DLL
cd shell_extension
build_cpp.bat

# 2. Package and install the MSIX (also imports the certificate when needed)
powershell -ExecutionPolicy Bypass -File build_msix.ps1 -Install -RestartExplorer
```

## Architecture

### COM Server (CompressVideoExtension.cpp)

- Implements `IExplorerCommand` interface
- CLSID: `{D4A8C520-E1C2-4F3E-9B7A-4A8D6C3E5F21}`
- Menu text: "Compress to ~9MB"
- `GetState()` returns `ECS_HIDDEN` unless **every** selected item has a supported video extension
- On click: launches `app.exe` from the installed path with the selected file as argument

### App Discovery

The DLL finds `app.exe` by:
1. Reading the install path from registry (set by Inno Setup installer)
2. Falling back to hardcoded path: `C:\Program Files\Compress to 9MB\app.exe`

### Packaging (MSIX)

- `AppxManifest.xml` defines the package identity, the COM surrogate server, and one
  `desktop4:ItemType` per supported video extension — there is **no `*` item**
- `build_msix.ps1` builds the DLL, stages the manifest/DLL/`dist/app.exe`/logos in `staging/`,
  writes `mapping.txt`, signs the package, and can install it for the current user
- `staging/`, the built `.dll`/`.msix`, `mapping.txt`, and certificates are git-ignored

## Key Files

| File | Purpose |
|------|---------|
| `CompressVideoExtension.cpp` | COM server implementation |
| `exports.def` | DLL export definitions |
| `AppxManifest.xml` | MSIX package manifest |
| `build_cpp.bat` | Compile DLL with MSVC |
| `build_msix.ps1` | Build, stage, sign, and install the MSIX |
| `install_msix.ps1` | Shortcut to `build_msix.ps1 -Install` |
| `uninstall_msix.ps1` | Remove MSIX package |
| `register.reg` | Legacy COM registration (non-MSIX) |
| `unregister.reg` | Remove legacy COM registration |

## Gotchas

- **MSIX requires self-signed certificate** — `build_msix.ps1` generates one automatically, but it must be imported to Trusted Root on each machine
- **Explorer restart needed** — after installing, restart Explorer: `taskkill /f /im explorer.exe && start explorer.exe`
- **Admin required** — certificate import and the legacy HKLM registration need elevated privileges; installing a signed package for the current user does not
- **Never register under `*`** — that is what made the menu appear on every file. Use the video extension list in `AppxManifest.xml` / `register.reg`, and the `GetState()` guard in the DLL
- **Version bump for updates** — `Add-AppxPackage` refuses to replace an installed package with the same version; bump `Version` in `AppxManifest.xml` (currently `1.0.4.0`)
- **Both mechanisms coexist** — Inno Setup writes video-only legacy keys; MSIX adds the modern menu. They do not conflict.

## Troubleshooting

### Context menu not appearing after install

1. Verify MSIX is installed: `Get-AppxPackage *Compress*`
2. Check certificate is in Trusted Root: `certmgr.msc` → Trusted Root Certification Authorities
3. Restart Explorer: `taskkill /f /im explorer.exe && start explorer.exe`
4. Try legacy registration instead: merge `register.reg`

### DLL not loading

1. Check the DLL is signed correctly: `signtool verify /pa CompressVideoExtension.dll`
2. Verify CLSID in registry matches `AppxManifest.xml`
3. Check MSIX package status is "OK": `Get-AppxPackage *Compress* | fl`

### Menu appears on non-video files

An old build registered the command under `HKEY_CLASSES_ROOT\*\shell\CompressVideo`. Delete that
key (administrator) and install the current package/installer. The current manifest has no `*`
item, and `GetState()` hides the command for non-video extensions.

---

Related: [[docs/features/entry-modes]] | [[docs/build/build-and-release]] | [[docs/integrations/ffmpeg]]
