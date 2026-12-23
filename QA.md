# Verification: CutCheck 0.3.0

**48 automated tests** exercise cue parsing, Unicode, nested overlaps, rebasing and boundary conditions, unmodified sources, optional audio signal detection, real ffprobe inspection, loopback requests and temporary-media cleanup after success/error. The Linux test run used Python 3.12 and FFmpeg/ffprobe with no skipped media tests.

**Real browser, synthetic files:** Three Playwright checks ran on Chromium 158. They exercised automatic caption + video audit, keyboard file-selection controls, tagged findings with timestamps, error/warning filters, deep-scan activity and completion, malformed input, absent audio and all-silent synthetic audio, review of a contiguous excerpt, two downloads and a report with no source paths or caption text. Both zones highlighted on drag, accepted the matching generated MP4 or SRT, rejected the other file type and displayed the selected name/status. Native file input selection was also tested. In a generated, actually playable VP8 file, the full check reported one black frame (1.000–1.100 s) and an ending of 2.500–3.000 s. Keyboard and mouse seeking finished at the requested media times in Chromium. The downloaded CSV and JSON were inspected; original bytes were unchanged. Unsupported playback and incomplete scans had separate visible error paths. Sources were unchanged and tested viewport widths (320, 390, 760, 820 and 1280px) had no horizontal overflow.

**Limits:** Small synthetic files, not real client projects. Verified on Linux/headless Chromium only; macOS, Windows, native file picker dialogs, Safari/iPhone and assistive technology have not been tested on physical devices. The illustrative desktop and mobile screenshots show synthetic inputs, not external editor adoption or production outcomes.

## Repeat
1. Run `python3 -B -m unittest discover -s tests -v`.
2. With optional developer test tools Playwright, Chromium and FFmpeg installed, run `python3 -B scripts/browser_smoke.py` and `python3 -B scripts/interface_smoke.py`, plus `python3 -B scripts/picture_smoke.py`. Set the `CHROMIUM` environment variable to an installed Chromium executable if needed.
3. For a manual check, start `python3 studio.py`, select **Try a synthetic example** and click **Preview new SRT**. Expect 1 kept, 2 trimmed and 0 excluded cues. Download the new SRT and listen to its boundaries with your own matching video in your editor.

**Picture detector fixtures:** FFmpeg-generated clean motion, single black frame, trailing black ending, whole-track black, freeze lasting to EOF, variable-rate 400 ms black frame (actual PTS), unavailable FFmpeg, missing end duration and mismatched completion timing. Local trusted inputs only; no broad detector accuracy or false-positive rate measured.
