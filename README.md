# CutCheck

**Catch caption and export problems before client delivery.** Choose an SRT and/or its final video: CutCheck compares caption end times to the measured export, checks cadence and reading pace, and reports missing tracks. If captions still use a longer episode’s timeline, it can create a separate SRT for one continuous excerpt.

**Web toolkit 0.6.0 · CutCheck code: MIT.** The optional PDF engine is distributed under its [own license and third-party notices](web/vendor/qpdf/SOURCE.md). The web toolkit is the current version; the latest tagged local release is v0.3.0. To run the current toolkit and full local workspace together, download the main-branch source below. Runs on your computer; no cloud service, subscription, API key or account. No Python packages to install.

## Choose how to start

| I need to… | Use this |
| --- | --- |
| Convert or resize images, rebase an SRT excerpt, or check captions and basic browser video metadata | **[Open the current web toolkit (v0.6.0)](https://aditing.github.io/cutcheck/)** — 17 tools, no install or account. |
| Scan a finished export for black frames, freezes, audio near-silence, or advanced codec/track metadata | **[Download the current source ZIP](https://github.com/aditing/cutcheck/archive/refs/heads/main.zip)** and follow [local setup](#start-here). Python is required; media scans also require FFmpeg. |
| Use a reproducible older tagged release | **[Download v0.3.0](https://github.com/aditing/cutcheck/releases/tag/v0.3.0)** — this is the earlier export-review release, not the 17-tool web toolkit. |

Both current workflows process media locally; the hosted toolkit does not include the full FFmpeg scans.

![CutCheck workspace with separate subtitle and video drop zones](CutCheck-start.png)

## Who it helps and how it fits an editing workflow

CutCheck is a local, open-source pre-delivery quality-control utility for video editors preparing short-form clips, podcast excerpts, educational videos and multilingual captions. Run it **after exporting**, alongside the editor you already use:

| Problem | What CutCheck does |
| --- | --- |
| A short clip still has captions from the full recording | Previews a separate, rebased SRT for one continuous excerpt without overwriting the original. |
| Subtitle timing, readability or media metadata may be wrong | Flags overlapping cues, timing bounds, reading pace, dimensions, codecs and missing audio tracks. |
| A final export may contain an unexpected black flash, black tail or freeze | Optional local decoded-picture scan highlights review timestamps. |
| Dialogue may drop out during a caption | Optional local near-silence check flags suspect passages for listening. |
| Findings are difficult to hand off | Seek to a warning in the local preview; export a CSV checklist or JSON report. |

**Try it and verify it:** [Open the web toolkit](https://aditing.github.io/cutcheck/) · [Reproduce the test suite and see its coverage](QA.md) · [Report an issue](https://github.com/aditing/cutcheck/issues) · [Maintenance checklist](MAINTENANCE.md).

**Project status:** An early-stage MIT-licensed project maintained by Aditya Anand. v0.6.0 was verified with 97 automated tests and Chromium toolkit acceptance on Linux using synthetic files; see [QA](QA.md) for coverage and earlier release-specific results. Native macOS/Windows and NLE integration remain to be validated; external adoption has not been established. Feedback from practicing editors is welcome. The project aims to improve based on reproducible editing problems and tests rather than add features solely for their own sake. The tool complements professional editing software; it does not replace human playback review or certify an export.

## CutCheck Tools: 17 local utilities

**[Open the live web toolkit](https://aditing.github.io/cutcheck/)** — 17 browser-local tools, no account or file uploads.

Search by task (for example, **remove GPS** or **subtitle delay**) or browse by category. In 14 image, caption and editor tools, choose **Try an example** to work with a generated landscape image or two sample captions; you don’t need to provide a file. On supported browsers, you can also drop your own file onto its labeled field. The cropper outlines the selected rectangle before export, and caption, timecode, color and Base64 tools offer one-click copying. Nothing is stored between sessions.

![Actual 0.4.0 toolkit homepage, tested with synthetic examples](CutCheck-tools.png)

![Actual image conversion workspace with a generated sample](CutCheck-image-tool.png) The browser-only app can also be hosted as static files and processes images and captions entirely on-device. No login or server-side file processing is required for those tools. The full CutCheck workspace is available from the CutCheck Lite tool when running the Python launcher.

| Editor | Image | Captions |
| --- | --- | --- |
| CutCheck Lite (SRT + browser video metadata), frame/timecode calculator | Image format convert, resize, quality compression, crop, rotate/flip, metadata removal via re-encoding, image inspector, palette extraction, HEX/RGB convert, Base64 data URL | SRT to WebVTT, plain transcript, signed subtitle shift, SRT excerpt |

Image tools support local JPEG/PNG/WebP, subject to browser decoder and encoder availability. Unsupported output formats show an error rather than mislabeling the file. Compression is not a guaranteed size target. Re-encoding removes original metadata but may add encoder-defined metadata, change image quality/color profile, or flatten animation; originals are never overwritten. Subtitle tools support simplified UTF-8 SRT and do not invent alignment or correct timing automatically. Non-drop-frame timecode is explicitly distinct from wall clock time for fractional rates. CutCheck Lite checks browser-reported media metadata only: advanced picture/audio/codec checks require the full local CutCheck app with FFmpeg.

### Clip subtitles for a Reel or podcast excerpt
[Open the SRT excerpt tool](https://aditing.github.io/cutcheck/#srt-excerpt). Paste or choose the full SRT, enter the start and end of one continuous source range, and click **Preview excerpt**. Download a separate `-excerpt.srt` with sequential cue numbers and timings relative to the source IN point. For a clip beginning at 00:01:00.000, a cue starting at 00:01:02.000 starts at 00:00:02.000 in the output. Silent gaps are preserved.

IN is inclusive and OUT exclusive. Boundary cues are shortened in time, not rewritten: review the words against playback. Overlapping cues inside the selected interval and an empty result block export. Uses elapsed time, not SMPTE frames; not for speed changes, jump cuts or automatic speech alignment. Nothing is uploaded and no source is overwritten.

### Unlock PDF (document tool)
[Open Unlock PDF](https://aditing.github.io/cutcheck/#pdf-unlock), choose or drop one PDF (up to 20 MiB), enter its known password and download a new copy. The original stays intact. The browser loads the bundled [qpdf engine](web/vendor/qpdf/SOURCE.md) only when you run the tool. The file and password are processed in a disposable local worker, never sent to a server. The output is no longer password-protected: store it accordingly.

An opening password works only on files with unrestricted permissions. If any copying, modification or printing permissions are restricted, the actual owner password is required. No password recovery or guessing. Supported standard password encryption only. Malformed/unsupported files and recognized signature fields are refused; do not use on signed or certified documents because rewriting can invalidate signatures. Tested on Chromium; physical iPhone/Safari and unusually large or complex documents are not verified.

### Additional full CutCheck checks
- Open the full workspace at `/cutcheck` from the launcher home; choose video only when no caption file is available. The report explicitly says captions were not checked. Optional audio scan flags quiet ranges for manual listening.
- Select a delivery canvas (vertical, horizontal or square 1080) and target **average** frame rate. These are your own requested settings, not social-platform policy or a guarantee of constant frame rate. The metadata summary shows display dimensions, average FPS and audio sample rate/channels when reported.
- Configure caption maximum line count and characters per line; both default off. Plain-text VTT and transcript downloads are offered when the caption track passes structural checks. These optional exports contain caption words, while the QA JSON and CSV omit them.

### Static hosting and GitHub Pages
The static toolkit is built from the hub source into `docs/`:
```sh
python3 scripts/build_static_site.py
```
The [public GitHub Pages site](https://aditing.github.io/cutcheck/) serves `main/docs`. You can also serve the `docs/` directory with a local static HTTP server. Buildless ES modules need HTTP(S), so avoid opening the HTML with a `file://` URL. On static hosting, CutCheck Lite runs in the browser; the advanced workspace runs from the local Python launcher in the repository source (or an older tagged release), never a hosted media backend. No personal files are part of the static build.

## Start here
**Download:** For the current v0.6.0 toolkit plus the full local workspace, [download the main-branch ZIP](https://github.com/aditing/cutcheck/archive/refs/heads/main.zip) (or choose **Code → Download ZIP**). The older tagged v0.3.0 release does not contain the current toolkit. Extract the ZIP and open the folder containing `studio.py`. Do not run from inside a compressed archive. Use a currently supported Python 3; Python 3.12 is the version tested here. Download it from [Python.org](https://www.python.org/downloads/) if needed.

**Mac, step by step:**
1. In Finder, double-click the ZIP to extract it. Inside the extracted folder, double-click **Open CutCheck.command** if your system permits it. If macOS asks you to bypass a security warning, **do not bypass it**; use Terminal below.
2. In Terminal type `cd ` (including the space), drag the extracted **folder** from Finder into Terminal, then press Return.
3. Run `python3 --version`, then `python3 studio.py`. The tools homepage opens in your browser. Select CutCheck Lite, then Open full local CutCheck for advanced FFmpeg checks. If it doesn't, open the exact `http://127.0.0.1:…` address printed in that Terminal window.
4. Keep Terminal open while working; press **Control+C** in it when finished.

**Windows:** Extract the ZIP, open the extracted folder in File Explorer, type `powershell` in its address bar and press Enter. Run `py --version`, then `py studio.py` (or `python studio.py` if that is your Python 3 command). Keep the window open; Ctrl+C stops it.

**Linux:** Open a terminal in the extracted folder, then `python3 --version` and `python3 studio.py`. Use `--no-browser` to only print the local address.

**Optional video and audio tools:** Subtitle checks and clip rebasing with a manually entered duration need Python only. Install **both ffprobe and ffmpeg** for inspecting a real video and running the optional sound scan. If you already use Homebrew on Mac: `brew install ffmpeg`. On Debian/Ubuntu: `sudo apt install ffmpeg`. For Windows and other setups, use a build linked from the [FFmpeg downloads page](https://ffmpeg.org/download.html); put the folder containing the executables on your PATH. Reopen Terminal and check `ffprobe -version` and `ffmpeg -version`. CutCheck never installs these tools for you.

**Tested:** Linux, Python 3.12 and headless Chromium; see [QA](QA.md) for release-specific automated checks and actual Chromium workflows across the toolkit and full workspace, including real file selection, image conversions, generated downloads, caption tools, browser metadata, FFmpeg scans and phone-sized layouts. Native Windows, macOS, Safari and iPhone are not verified; viewport tests are not physical-device tests.

## Your first full CutCheck check
1. **Drop or choose the subtitle file.** It is checked immediately. “Try a synthetic example” needs no files.
2. **Select the final video** for a duration/track check. FFmpeg’s **ffprobe** must be installed for this option. File badges show what has loaded or been inspected. The result updates without a separate Run button; filter the findings by errors or warnings and jump to the printed cue time in your editor. “Save QA report” creates JSON without subtitle text or source paths.
3. **Only if the file still uses full-episode timing:** open **Clip captions → Set clip timing**, enter the exact source **in-point**, and preview. The selected export supplies clip length by default; you may instead enter the target duration. The preview shows kept, boundary-trimmed and excluded cues, checks the result against the measured export, and downloads a separate `.clip.srt`. The same file is never edited in place.

**Example:** if the excerpt starts at 00:00:11.000 and lasts 8,000 ms, a source cue at 00:00:10.000–00:00:12.500 becomes 00:00:00.000–00:00:01.500. No offset is inferred from the first cue. Invalid or ambiguous timing, overlapping cues or an empty result block downloading the new SRT. Intentional overlaps are not auto-repaired. A boundary-clipped cue keeps its text; listen for words that no longer fit. For jump cuts, sped-up or reordered footage, use an editing timeline or a transcript alignment tool instead.

### Review visible export glitches (optional)
Add your finished video and SRT, open **Review settings** and enable **Scan for black frames and frozen pictures** only when useful. It decodes the selected video locally. This is **not** part of the default metadata check.

A near-black frame between cuts, a long still image or an unexpected black tail can be easy to miss. Click a finding’s timestamp to pause and seek the local preview. For example, a one-frame flash at 10 fps is 0.100 s; **Check ending** identifies a near-black span that continues through the last decoded picture. A fade to black, a static title and a deliberately held image may all be correct. The tool does not repair footage or certify delivery.

**What is measured:** Actual decoded presentation timestamps, not an assumed frame rate. Frames are fitted into a 480 × 480 analysis box without dropping frames. FFmpeg blackdetect flags a frame when at least 98% of the proxy’s pixels fall below its 5% luma threshold. Freezedetect flags low-change stretches of at least 1.5 s at −50 dB difference. It is not exact duplicate-frame matching. It will miss many kinds of corruption, short held frames, fine local motion and non-black flashes. Proxies may differ from a color-managed master (especially HDR or alpha). A freeze shorter than the sampling evidence or a high-motion discontinuity can be missed. “Coverage” is the selected video track, not an independent measurement of audio coverage.

**Limits and failures:** At most five minutes, 18,000 decoded frames, up to 4096 × 2160 pixels in either orientation, 256 MiB local video selection and a 90-second decode timeout. Only one picture scan runs at once. Missing/incompatible FFmpeg filters, undecodable input, uncertain end timing or an exceeded bound produce an explicit incomplete-check warning rather than a clean picture result. No scanning is done in the background after the server is shut down. If a particular FFmpeg build does not support these options, use a current build; the default checks still work.

### Review at a timestamp and hand off a checklist
CutCheck’s preview uses the selected local file directly in your browser. A supported video can be played, paused or scrubbed with native controls. When a timestamp is available and within the playing file, activate it by mouse or keyboard to seek and pause. Browser codec support varies; if playback fails, read the timestamp in your editor instead. A clean scan is not proof that a particular browser or client device can play a file.

**Download checklist** writes a standard CSV with severity, stable issue code, start and end time where known, cue number where relevant and a short fixed review action. The CSV excludes file paths, original file names, free-text metadata and subtitle content. Untimed findings have blank time fields. Use it in a spreadsheet or as a manual review list beside your editor; it does **not** import markers into an NLE or modify an editor timeline. JSON reports also omit source text but contain more technical metadata.

![Synthetic export reviewed locally, with time-stamped picture findings and a preview](CutCheck-picture.png)

### Optional signal-level audio review
In **Review settings**, enable **Scan audio for near-silence during captions** for an export up to five minutes long. FFmpeg looks for at least two seconds below −50 dB in the selected default audio mix; a warning appears only if the region intersects a speech-like caption by at least 250 ms. Standalone bracketed or parenthetical stage directions and music-note symbols don't count as dialogue. It does not identify speakers, transcribe words, detect dialogue masked by music or prove the client heard anything. A missing optional decoder/track leaves the basic audit available; a video that cannot be probed can be deselected for subtitle-only review. Watch flagged passages.

### Privacy, limits and language
The UI uses a fresh **127.0.0.1-only** address; no external scripts, analytics, storage or API. A selected local video is temporarily copied to this computer’s temp folder for probing, then removed. Enabling the optional sound scan requires a second local read. Close the tab and stop the server after use. The interface accepts SRTs up to 2 MiB/5,000 blocks and video files up to 256 MiB. Larger videos can use the basic CLI directly with no extra temporary media copy. No confidential material belongs in bug reports; reports still include timing and media metadata. The included screenshot and samples use invented captions.

English, Hindi and mixed-script UTF-8 text are preserved. Reading-speed warnings count code points, not words, grapheme clusters or language-specific comprehension. Thresholds are adjustable editorial suggestions, not universal accessibility guidelines.

## Why combine these checks?
Editors have reported captions retaining sequence timing after exporting a selected range ([Adobe Community example](https://community.adobe.com/questions-729/subtitle-timings-are-off-after-export-a-specific-clip-1419509)) and audio unexpectedly dropping from exports ([example](https://community.adobe.com/questions-729/premiere-pro-2022-audio-cutting-in-and-out-after-export-1384238)). These reports illustrate problems, not their prevalence. [ClipCaptionKit](https://clipcaptionkit.com/tools/split-srt-by-timestamp) and subtitle editors already perform timing adjustments; CutCheck’s intended convenience is a single private local workflow for the cut, captions and checks together. The optional signal scan uses [FFmpeg silencedetect](https://ffmpeg.org/ffmpeg-filters.html#silencedetect). No broad claim of novelty or time saved. Editors have also described [black frames at transitions](https://community.adobe.com/bug-reports-728/warp-stabilizer-causing-black-frames-at-transitions-1640267) and [extra time at the end of an export](https://community.adobe.com/bug-reports-728/export-adds-several-seconds-to-render-even-though-out-is-marked-1554460). Tools such as [Frame Checker](https://github.com/kuvk/frame-checker) already check black and frozen frames. CutCheck combines review with the captions and final cut; its checks use documented [blackdetect](https://ffmpeg.org/ffmpeg-filters.html#blackdetect_002c-blackdetect_005fvulkan) and [freezedetect](https://ffmpeg.org/ffmpeg-filters.html#freezedetect) filters.

## Test
```sh
python3 -m unittest discover -s tests -v
node --test tests/*.mjs
```
The basic UI needs only Python; media checks need FFmpeg tools. There is also an optional browser test for contributors (`scripts/browser_smoke.py`) using Playwright + Chromium with FFmpeg. If using a preinstalled Chromium, set `CHROMIUM` to its executable path. These test-only tools are not installed by the app. See QA.md for tested cases and limitations.

## Command-line mode
Requires Python 3.8+; no pip packages, API keys or network connection. Open Terminal in the extracted folder:

```sh
python3 cutcheck.py examples/clean.srt --duration-ms 8000
python3 cutcheck.py examples/needs-review.srt --duration-ms 8000
python3 cutcheck.py captions.srt --media final.mp4 --portrait --web-compat
python3 cutcheck.py captions.srt --media final.mp4 --json > report.json
python3 -m unittest discover -s tests -v
```

The first command should print **3 valid cues, 0 errors, 0 warnings**. The second intentionally exits with code 1 and identifies the overlapping cue, fast reading pace, short display time and late end. Neither CLI command changes any media or subtitle. With the optional open-source FFmpeg tools installed, the tests also generate a tiny synthetic video and exercise ffprobe; otherwise that integration test is skipped. No third-party media is bundled.

## What is checked
- Chronological starts, nonpositive duration, empty or malformed cue blocks, overlapping intervals (including nested cues), caption end vs the video track's duration or an explicit length. Uses container duration as fallback if video-track duration unavailable.
- Advisory reading pace and minimum cue duration. A large gap check is optional since music and intentional pauses are common. Text, JSON and CI-style exit status.
- With `--media`: coded dimensions, sample aspect ratio, rotation, derived display orientation, selected video/audio codec and presence of an audio track. Defaults to the flagged default video/audio track if present, otherwise the first usable track; cover art is excluded. No audio track and unknown duration are warnings. The basic CLI/metadata check does not detect silence. The optional Studio signal check is described above. Audio or video stream start-time offsets are not compensated for: export an aligned, zero-based timeline for comparison.
- `--portrait` warns about nonportrait display, not exact 9:16; `--web-compat` warns about non-H.264 or non-AAC codecs, not a real device playback test. Neither option runs unless requested. Only local MP4/MOV and MKV/WebM families are accepted for probing. Use a current trusted ffprobe installation.

## Result contract
Exit **0**: no structural error (may have advisory warnings). **1**: structural/timeline errors, or warnings with `--strict`. **2**: input, CLI, encoding or dependency error (diagnostic on stderr; no JSON report). JSON reports include `version`, `valid_cues` (cues with a parseable positive interval, not a count of issue-free cues), `duration_ms`, `media`, `errors`, `warnings`, and `findings`. Each finding has severity, stable machine code, human description and, when applicable, one-based block position and start in milliseconds. Reports intentionally omit caption text and media paths.

## Tune it for the actual edit
```sh
python3 cutcheck.py video.srt --media reel.mov --min-cue-ms 150 --max-cps 26 --max-gap-ms 2000 --tail-tolerance-ms 40
```
Defaults are prototype editorial preferences, **not** universal accessibility or social-platform rules. Reading pace counts normalized Unicode code points including spaces, not grapheme clusters or language-specific reading effort. Word-by-word captions and music sections may trigger intentional warnings. Validate with playback and human judgment, especially for mixed Hindi/English. Simplified UTF-8 SRT is supported: optional numeric indexes, comma/period milliseconds, optional plain i/b/u tags, blank lines between cues. No WebVTT input, styling extensions, dialogue alignment, cropping, millisecond speech matching, intelligibility or burned-in caption analysis. An SRT imported into an editor/player on a different timeline can be offset even when this report is clean.

## Troubleshooting
- **No tab opens / connection refused:** leave the launcher running. Use the current URL printed by the process; an old bookmark may point to a different port. Do not publish or forward the loopback server.
- **Video inspection unavailable:** run `ffprobe -version` in the same terminal. If unavailable, install FFmpeg as above or remove the video for a subtitle-only check. If only the optional sound scan fails, the basic report remains available.
- **Wrong subtitle encoding or timing:** use a UTF-8 SRT, a blank line between cues, and a positive interval with milliseconds. For clip settings, `00:12:04.250` is valid; `00:12:04:06` (frames) is not.
- **Captions still sound wrong after a clean check:** listen in your editor. A clean structural report does not establish word timing, intelligibility, or speaker sync.
- **Large exports:** the interface caps local video transfers at 256 MiB. Use the CLI on the original large video for a quick metadata check; the optional audio scan is for short exports.

## Bugs, feedback and contribution
Use **Issues → New issue → Bug report**. Include the version, OS, browser, enabled checks, expected vs actual behavior and the smallest *invented* SRT that reproduces it. Do not post client captions, private paths or video/audio. See [CONTRIBUTING](CONTRIBUTING.md), [maintenance](MAINTENANCE.md), [privacy](SECURITY.md) and [test coverage](QA.md). All examples are original synthetic fixtures. Licensed under [MIT](LICENSE).
