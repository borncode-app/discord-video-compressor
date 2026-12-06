# Design System: BornCode Compress

This document records the UI design of **BornCode Compress (~9MB)**. The brand itself comes from the
BornCode brand kit (`borncode-logo/DESIGN.md`); this file covers how that brand is applied in this
desktop app.

Source of truth in code:

| What | Where |
| --- | --- |
| Colour and font tokens | `app.py` (`BRAND_*`, `ui_font`) |
| Shared widgets | `app.py` (`brand_button`, `brand_entry`, `apply_brand_icon`) |
| Logo and icon | `assets/brand/borncode-video-horizontal.png`, `assets/brand/borncode-video.ico` |
| Main window | `app.py` (`App`) |
| Progress window | `app.py` (`show_compress_progress`) |
| Context menu | `shell_extension/CompressVideoExtension.cpp`, `AppxManifest.xml` |

---

## 1. Principles

- **Soft glass:** light blue/white surfaces, thin cool borders, no heavy shadows.
- **One accent:** BornCode blue `#2D4799`; white content cards on `#F5F8FC`.
- **Readable first:** ink `#16213E` on white or surface; sky blue is never body text.
- **Quiet motion:** none in the app; the progress bar is the only moving element.

## 2. Colour

| Token | Hex | Use |
| --- | --- | --- |
| `BRAND_BLUE` | `#2D4799` | Primary buttons, progress bar, focus |
| `BRAND_BLUE_LIGHT` | `#4067BA` | Button hover |
| `BRAND_SKY` | `#6FA3E0` | Brand highlight (logo only) |
| `BRAND_SURFACE` | `#F5F8FC` | Window and header background |
| `BRAND_SURFACE_2` | `#D9E2EE` | Card border, progress trough |
| `BRAND_INK` | `#16213E` | Headings and primary text |
| `BRAND_MUTED` | `#3B4C86` | Labels, status, secondary text |
| `BRAND_WHITE` | `#FFFFFF` | Content card |

Contrast: `#2D4799` on `#F5F8FC` = 7.97:1; `#16213E` on `#F5F8FC` = 14.92:1; white on `#2D4799` =
8.49:1. Sky blue is not used for text.

## 3. Typography

| Role | Font | Size / weight |
| --- | --- | --- |
| UI text | Noto Sans Thai → Leelawadee UI → Segoe UI | 9-10 pt |
| Headings / buttons | same stack | 10-12 pt bold |
| Wordmark | Comfortaa (rendered in the logo PNG) | — |

`ui_font()` picks the first installed family, so Thai and Latin both render.

## 4. Layout

- Window: `520x500`, fixed size, `#F5F8FC` background.
- Header: horizontal BornCode logo (~260 px wide), tagline in muted blue.
- Content: one white card with a 1 px `#D9E2EE` border, 20 px outer padding, 16 px inner padding.
- Rows: label → readonly path field → secondary button; the primary action spans the card width.
- Progress window: `380x150`, thin border, blue determinate/indeterminate bar, percent label.

## 5. Components

| Component | Treatment |
| --- | --- |
| Primary button | Solid `#2D4799`, white bold text, flat, 10 px vertical padding, hover `#4067BA` |
| Secondary button | White fill, blue text, 1 px border, hover `#DCEBFB` |
| Path field | Readonly white entry, 1 px `#D9E2EE` focus border, 9 pt |
| Fast mode toggle | Checkbox, `#3B4C86` label, white select colour |
| Status label | 10 pt bold, `#3B4C86` |
| Progress bar | `clam` ttk theme, `#2D4799` bar on `#D9E2EE` trough |
| Dialog | Native Tk messagebox; titles prefixed `BornCode •` |
| Context menu | Native Windows 11 `IExplorerCommand`, titled `Compress to ~9MB` |

## 6. Icons

- `assets/brand/borncode-video.ico` — multi-size app/window/installer icon; the play mark is
  integrated into the layered logo mark.
- `shell_extension/Assets/Square44x44Logo.png` and `Square150x150Logo.png` — MSIX package logos.
- The Explorer command returns the installed `app.exe` for its menu icon.

## 7. Motion

None. The only animated element is the indeterminate progress bar before the first FFmpeg
timestamp arrives; it switches to determinate.

## 8. Accessibility

- Text meets WCAG AA on the surface and white card.
- Primary action has a 44 px-class hit area; secondary buttons have visible borders.
- The long-video warning is a native Yes/No dialog with a direct question.

## 9. Screenshots

| Shot | File |
| --- | --- |
| Main window | `docs/demo/main-window.png` |
| Progress | `docs/demo/progress.png` |
| Long-video warning | `docs/demo/long-video-warning.png` |
| Success | `docs/demo/success.png` |
| CLI | `docs/demo/cli.png` |
| Right-click (video) | `docs/demo/context-menu-video.png` |
| Right-click (text file) | `docs/demo/context-menu-non-video.png` |
