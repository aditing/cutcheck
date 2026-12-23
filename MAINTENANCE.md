# Maintenance checklist
1. Reproduce a report with a minimal synthetic fixture. Never request client files, private captions or credentials. Separate structural errors from adjustable editorial warnings.
2. Add a focused regression test before changing the relevant behavior; preserve stable diagnostic codes and document report schema changes.
3. Run the unit/integration suite and the toolkit acceptance and native browser smoke tests. Check the demo, rebase boundaries, audio fallback, downloads and keyboard use. Repeat at a narrow and a desktop viewport. Run `node --test tests/*.mjs`, regenerate `docs/` from `scripts/build_static_site.py`, and keep the static tools free of file uploads and third-party scripts.
4. Before a release, verify archive contents and line endings, inspect the UI screenshots, update CHANGELOG and QA, and label only actually tested platforms as tested.
5. Prefer useful reports from editors working with multilingual captions over speculative features. No fixed turnaround or compatibility guarantee. Priorities: owned-export playback checks on macOS and Windows, then false-positive and language-specific feedback.
