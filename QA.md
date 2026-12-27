# Web toolkit 0.6.0: SRT excerpts

Tested on Linux with synthetic captions: 59 Python tests and 38 JavaScript tests. The excerpt cases cover half-open intervals, partial edge cues, silent gaps, Unicode/multiline text, output renumbering, invalid ranges, overlapping selections and empty results.

The Chromium toolkit acceptance script opens the catalog, chooses an SRT, sets both source boundaries, previews the kept/trimmed/excluded counts, downloads the excerpt and compares its bytes with the expected SRT. Editing an endpoint invalidates the previous download. It also checks the catalog at 320, 390 and 1280 px. This is browser testing, not verification on a physical phone or in an NLE.

# Web toolkit 0.5.0: Unlock PDF

On Linux Chromium 158, the dedicated end-to-end suite passed against both a static build and the Python launcher. All files were generated in memory, not bank statements or client files. The tests covered picker/drop, 320/390/1280-pixel layouts, wrong passwords, unrestricted opening passwords (RC4-128, AES-128 and AES-256), rejection of a restricted opening password, and successful export with the correct owner password. Plain files, damaged/non-PDF input, signature fields, Clear and stale-download removal were also checked. Downloaded files independently reopened with PyMuPDF: two pages, selectable text, author metadata, and no encryption dictionary. Processing only requested three fixed same-origin engine resources via GET, with no document/password in URLs or request bodies. No credentials or names appeared in console output. Physical phones and Safari are untested. Regressions: 59 Python and 34 JavaScript tests passed; all 16 catalog routes and the 13 existing generated-example workflows passed Chromium acceptance. One initial generated JPEG example timed out at the default five-second expectation; the full suite passed on rerun with a 20-second expectation.

To reproduce: serve `docs/` on localhost (or run `python studio.py --no-browser`), install Playwright Python bindings and PyMuPDF for QA only, then run `python scripts/pdf_acceptance.py LOCAL_SITE_URL CHROMIUM_EXECUTABLE`. No Python dependencies are used by the published browser tool. Regenerate static assets using `python scripts/build_static_site.py`.

# Toolkit UX refinement verification

- 59 Python tests and 34 JavaScript tests passed. The Python launcher serves the new shared workspace module, and Pages includes the same source.
- Chromium 158 on Linux exercised all 15 workspaces at viewport widths of 1280, 390 and 320 pixels, checked actual output downloads and file rejection, and processed the generated examples for all 13 file-based tools. Catalog search can find the cleaner by “remove GPS”; returning to the catalog restores focus to the tool used.
- A synthetic landscape verified the crop overlay at half width and its removal for invalid bounds. Valid SRT drops were processed and an incompatible drop preserved the selected image. Clipboard checks verified the transcript, timecode, CSS RGB value and Base64 data URL. The toolkit made no HTTP requests during the tested tool operations.
- Independent review reproduced lost keyboard focus during example loading and delayed clipboard permission rejection overwriting newer color state. Both were fixed and verified in Chromium.
- These were desktop Chromium and emulated phone-width checks, not physical iPhone/Safari or screen-reader validation.

# Verification: CutCheck 0.4.0 toolkit

**91 automated checks passed:** 59 Python checks (including native probe/FFmpeg and loopback integration) and 32 Node checks for the browser-only tools and registry. All ran on Linux with synthetic files and no skipped cases. Source review was independent of implementation and led to fixes for routing/focus, stale color conversion state, and control layout.

**Actual Chromium 158.0.8127.0:** 15/15 tool routes and forms opened; search, reset, category counts, keyboard skip preservation, layout widths 1280/390/320 px, all eight image utilities, real PNG/JPG/WebP encoding and output downloads, corrupt inputs, stale-download invalidation, SRT conversion/shift/transcript, report redaction, color conversion, frame calculator, Base64 round-trip, and browser-reported video-only WebM metadata passed. The toolkit acceptance run captured no page errors and no HTTP(S) requests during tool use; initial assets loaded only from the same origin. All image/video inputs were synthetic. The screenshot files depict the actual tested interface.

**Advanced local workspace:** all four Chromium workflows passed: delivery metadata and line-check exports, original caption/rebase/audio checks, interactive drag/drop + responsive + optional audio busy state, and actual picture scan with timestamp seek / JSON-CSV downloads. Original synthetic source bytes were unchanged. No native Resolve import is included.

**Limits:** Chrome on Linux only. No physical iPhone/Safari, macOS/Windows, accessibility assistive technology, full cross-browser or independent editor adoption claims. Browser codecs and image encoders vary. The tool reviews measurable conditions, not subjective content quality or device compatibility. No user/client files were involved.

Repeat: `python3 -B -m unittest discover -s tests -v` and `node --test tests/*.mjs`. For a supported browser, run `scripts/toolkit_acceptance.py` against the served hub (see script header), and the full-workspace smoke scripts: `browser_smoke.py`, `interface_smoke.py`, `picture_smoke.py`, and `delivery_smoke.py`.

---

# Verification: CutCheck 0.3.0

**48 automated tests** exercise cue parsing, Unicode, nested overlaps, rebasing and boundary conditions, unmodified sources, optional audio signal detection, real ffprobe inspection, loopback requests and temporary-media cleanup after success/error. The Linux test run used Python 3.12 and FFmpeg/ffprobe with no skipped media tests.

**Real browser, synthetic files:** Three Playwright checks ran on Chromium 158. They exercised automatic caption + video audit, keyboard file-selection controls, tagged findings with timestamps, error/warning filters, deep-scan activity and completion, malformed input, absent audio and all-silent synthetic audio, review of a contiguous excerpt, two downloads and a report with no source paths or caption text. Both zones highlighted on drag, accepted the matching generated MP4 or SRT, rejected the other file type and displayed the selected name/status. Native file input selection was also tested. In a generated, actually playable VP8 file, the full check reported one black frame (1.000–1.100 s) and an ending of 2.500–3.000 s. Keyboard and mouse seeking finished at the requested media times in Chromium. The downloaded CSV and JSON were inspected; original bytes were unchanged. Unsupported playback and incomplete scans had separate visible error paths. Sources were unchanged and tested viewport widths (320, 390, 760, 820 and 1280px) had no horizontal overflow.

**Limits:** Small synthetic files, not real client projects. Verified on Linux/headless Chromium only; macOS, Windows, native file picker dialogs, Safari/iPhone and assistive technology have not been tested on physical devices. The illustrative desktop and mobile screenshots show synthetic inputs, not external editor adoption or production outcomes.

## Repeat
1. Run `python3 -B -m unittest discover -s tests -v`.
2. With optional developer test tools Playwright, Chromium and FFmpeg installed, run `python3 -B scripts/browser_smoke.py` and `python3 -B scripts/interface_smoke.py`, plus `python3 -B scripts/picture_smoke.py`. Set the `CHROMIUM` environment variable to an installed Chromium executable if needed.
3. For a manual check, start `python3 studio.py`, select **Try a synthetic example** and click **Preview new SRT**. Expect 1 kept, 2 trimmed and 0 excluded cues. Download the new SRT and listen to its boundaries with your own matching video in your editor.

**Picture detector fixtures:** FFmpeg-generated clean motion, single black frame, trailing black ending, whole-track black, freeze lasting to EOF, variable-rate 400 ms black frame (actual PTS), unavailable FFmpeg, missing end duration and mismatched completion timing. Local trusted inputs only; no broad detector accuracy or false-positive rate measured.
