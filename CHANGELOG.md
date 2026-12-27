# Changelog

## 0.6.0 · Caption excerpts in the browser
- Clip a full SRT to one continuous source interval, preview the exact rebased captions, and export a separate SRT without installing Python.
- Reports kept, excluded and boundary-trimmed cues; preserves text and pauses. No account, upload, or new dependency.

## 0.5.0 · Device-local PDF unlock
- One new document workspace for authorized password removal, with a 20 MiB input cap and a new PDF download. No remote file processing or credential storage.
- Standard PDF permissions enforced before export: restricted files require the owner password. Signed form fields are refused.
- Vendored qpdf 12.4.2 engine, loaded only on demand. See its separate notices and checksums in `web/vendor/qpdf/`.

## 0.4.0 · Local creative toolkit
- Searchable homepage with 15 local image, caption and editor utility workspaces.
- Browser-only CutCheck Lite plus full local CutCheck for optional FFmpeg audio and picture scans.
- Full CutCheck accepts video-only review, optional resolution/FPS targets, extra metadata, caption line limits and VTT/transcript exports.
- No account, external uploads or telemetry for tools. No native Resolve integration claimed.

## 0.3.0 · Review the export
- Opt-in, bounded black-frame, black-tail and low-change/freeze checks on the delivered video. Per-frame timing, exact checked range, no automatic repairs.
- Private browser preview: seek available findings without uploading or changing the file; visible alternative for unsupported playback.
- Download a timing-only CSV checklist alongside the QA JSON. No native NLE marker import claimed.


## 0.2.1 · Editor workspace
- Drag and drop or select inputs, see named file and scan states, and remove either input without restarting.
- Filter findings by severity and see their cue locations. Keyboard focus, reduced-motion support, mobile layout, and metadata-only downloads are preserved.
- Existing audio and caption analysis algorithms remain unchanged.

## 0.2.0 – local interface prototype
Added a local browser UI with automatic SRT/export preflight, manual in-point rebase for a contiguous clip, a separate new-caption download, optional near-silence warnings, downloadable QA reports and browser/integration tests. Existing CLI remains supported. Nothing published, no package registry upload.

## 0.1.0 – CLI prototype
Original local CLI and 15 tests.
