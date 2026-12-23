#!/usr/bin/env python3
"""CutCheck: local, read-only preflight for one short video and its captions."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

VERSION = '0.4.0'
STAMP = r'(\d{2,}):([0-5]\d):([0-5]\d)[,\.](\d{3})'
TIMING = re.compile(r'^' + STAMP + r'\s*-->\s*' + STAMP + r'$')
TAGS = re.compile(r'</?(?:i|b|u)>', re.I)


def ms(parts):
    h, m, s, sub = map(int, parts)
    return ((h * 60 + m) * 60 + s) * 1000 + sub


def audit_srt(raw, opts, duration_ms, add):
    stripped = raw.lstrip('\ufeff').strip()
    if not stripped:
        add('error', 'empty_srt', 'No subtitle cues found.')
        return 0
    previous_start = max_end = -1
    owner = None
    valid = 0
    for n, block in enumerate(re.split(r'\n[ \t]*\n+', stripped.replace('\r\n', '\n').replace('\r', '\n')), 1):
        lines = block.splitlines()
        if lines and lines[0].strip().isdecimal():
            lines = lines[1:]
        match = TIMING.fullmatch(lines[0].strip()) if lines else None
        if not match:
            add('error', 'bad_timing', 'Expected HH:MM:SS,mmm --> HH:MM:SS,mmm.', n)
            continue
        start, end = ms(match.groups()[:4]), ms(match.groups()[4:])
        if end <= start:
            add('error', 'bad_interval', 'End is not after start.', n, start)
            continue
        valid += 1
        if previous_start > start:
            add('error', 'out_of_order', 'Cue starts before preceding cue.', n, start)
        elif max_end >= 0 and start < max_end:
            add('error', 'overlap', f'Overlaps cue {owner} by {min(max_end, end)-start} ms.', n, start)
        elif max_end >= 0 and opts.max_gap_ms and start-max_end > opts.max_gap_ms:
            add('warning', 'long_gap', f'{start-max_end} ms since prior covered interval.', n, start)
        if max_end < end:
            max_end, owner = end, n
        previous_start = start
        if duration_ms is not None and end > duration_ms + opts.tail_tolerance_ms:
            add('error', 'past_video_end', f'Ends {end-duration_ms} ms beyond media.', n, start)
        span = end-start
        text = ' '.join(TAGS.sub('', ' '.join(lines[1:])).split())
        if not text:
            add('error', 'empty_cue', 'No visible cue text.', n, start)
        else:
            cps = len(text)*1000/span
            if cps > opts.max_cps:
                add('warning', 'reading_pace', f'{cps:.1f} code points/sec (target ≤ {opts.max_cps:g}).', n, start)
        # Optional line layout checks use nonempty, normalized visible lines.
        visible_lines = [' '.join(TAGS.sub('', line).split()) for line in lines[1:]]
        visible_lines = [line for line in visible_lines if line]
        max_lines = getattr(opts, 'max_lines', 0)
        max_line_chars = getattr(opts, 'max_line_chars', 0)
        if max_lines and len(visible_lines) > max_lines:
            add('warning', 'too_many_lines', f'{len(visible_lines)} visible lines (target ≤ {max_lines}).', n, start)
        longest = max(map(len, visible_lines), default=0)
        if max_line_chars and longest > max_line_chars:
            add('warning', 'long_caption_line', f'Longest line: {longest} code points (target ≤ {max_line_chars}).', n, start)
        if span < opts.min_cue_ms:
            add('warning', 'short_cue', f'Display time {span} ms (target ≥ {opts.min_cue_ms}).', n, start)
    return valid


def probe_media(path):
    executable = shutil.which('ffprobe')
    if not executable:
        raise ValueError('Install FFmpeg/ffprobe for --media; subtitle-only mode needs only Python.')
    loc = Path(path).resolve(strict=True)
    if not loc.is_file():
        raise ValueError('Media input must be a regular local file.')
    args = [executable, '-v', 'error', '-protocol_whitelist', 'file',
            '-format_whitelist', 'mov,matroska,webm', '-show_format', '-show_streams',
            '-of', 'json', str(loc)]
    try:
        proc = subprocess.run(args, capture_output=True, timeout=30, check=False)
        if proc.returncode:
            raise ValueError('ffprobe could not read this local MP4/MOV/MKV/WebM file.')
        return json.loads(proc.stdout)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('ffprobe exceeded 30 seconds.') from exc


def inspect_media(data, opts, add):
    streams = data.get('streams', [])
    videos = [s for s in streams if s.get('codec_type') == 'video' and not s.get('disposition', {}).get('attached_pic')]
    audios = [s for s in streams if s.get('codec_type') == 'audio']
    v = next((s for s in videos if s.get('disposition', {}).get('default')), videos[0] if videos else {})
    a = next((s for s in audios if s.get('disposition', {}).get('default')), audios[0] if audios else {})
    if not v:
        add('error', 'no_video', 'No non-cover-art video track.')
    if not a:
        add('warning', 'no_audio', 'No audio track. Confirm silence is intentional.')
    duration = None
    for value in (v.get('duration'), data.get('format', {}).get('duration')):
        try:
            d = float(value)
            if math.isfinite(d) and d > 0:
                duration = round(d * 1000)
                break
        except (ValueError, TypeError):
            pass
    if duration is None:
        add('warning', 'unknown_duration', 'Could not verify caption end against media duration.')
    w, h = int(v.get('width') or 0), int(v.get('height') or 0)
    rotation = next((i['rotation'] for i in v.get('side_data_list', []) if 'rotation' in i), v.get('tags', {}).get('rotate', 0))
    try:
        rotation = float(rotation) % 360
    except (ValueError, TypeError):
        rotation = None
    sar = v.get('sample_aspect_ratio', '1:1')
    dw, dh = w, h
    if sar and sar not in ('N/A', '0:1'):
        try:
            sn, sd = map(int, sar.split(':'))
            if sn > 0 and sd > 0:
                dw = w*sn/sd
        except (ValueError, ZeroDivisionError):
            pass
    if rotation in (90, 270):
        dw, dh = dh, dw
    if rotation not in (0, 90, 180, 270) or not dw or not dh:
        orientation = 'unknown'
    else:
        orientation = 'square' if abs(dw-dh)<0.01 else ('portrait' if dw<dh else 'landscape')
    if opts.portrait and v and orientation != 'portrait':
        add('warning', 'check_orientation', f'Display orientation is {orientation}; portrait requested.')
    if opts.web_compat:
        if v and v.get('codec_name') != 'h264':
            add('warning', 'video_codec', 'Video is not H.264; check target player compatibility.')
        if a and a.get('codec_name') != 'aac':
            add('warning', 'audio_codec', 'Audio is not AAC; check target player compatibility.')
    # Display dimensions are meaningful only for a known cardinal rotation and valid SAR.
    display_w = display_h = None
    if orientation != 'unknown' and sar not in ('N/A', '0:1'):
        try:
            sn, sd = map(int, (sar or '1:1').split(':'))
            if sn > 0 and sd > 0:
                display_w, display_h = round(dw, 6), round(dh, 6)
        except (ValueError, ZeroDivisionError):
            pass
    def rate(value):
        try:
            n, d = map(int, value.split('/'))
            result = n / d
            return round(result, 6) if math.isfinite(result) and 0 < result <= 1000 else None
        except (AttributeError, ValueError, ZeroDivisionError, OverflowError):
            return None
    def posint(value):
        try:
            n = int(value)
            return n if n > 0 else None
        except (ValueError, TypeError, OverflowError):
            return None
    return dict(duration_ms=duration, width=w, height=h, rotation_deg=rotation,
                display_width=display_w, display_height=display_h, avg_fps=rate(v.get('avg_frame_rate')),
                audio_sample_rate=posint(a.get('sample_rate')), audio_channels=posint(a.get('channels')),
                sample_aspect_ratio=sar, orientation=orientation, video_codec=v.get('codec_name'),
                audio_codec=a.get('codec_name'), audio_tracks=len(audios))


def run(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version', action='version', version='CutCheck ' + VERSION)
    p.add_argument('srt', help='UTF-8 subtitle file (SRT)')
    src = p.add_mutually_exclusive_group()
    src.add_argument('--media', help='Local MP4/MOV/MKV/WebM file; needs ffprobe')
    src.add_argument('--duration-ms', type=int, help='Known final video length instead of --media')
    p.add_argument('--portrait', action='store_true', help='Check for portrait display orientation')
    p.add_argument('--web-compat', action='store_true', help='Flag video/audio codecs other than H.264/AAC')
    p.add_argument('--json', action='store_true', help='Print machine-readable report')
    p.add_argument('--strict', action='store_true', help='Return failure for warnings as well')
    p.add_argument('--max-cps', type=float, default=20, help='Code points/sec advisory cap (default: 20)')
    p.add_argument('--min-cue-ms', type=int, default=250, help='Minimum cue duration (default: 250 ms)')
    p.add_argument('--max-gap-ms', type=int, default=0, help='Flag long inter-cue gaps; 0 disables')
    p.add_argument('--tail-tolerance-ms', type=int, default=0, help='Allow this much past video end')
    o = p.parse_args(argv)
    if (o.duration_ms is not None and o.duration_ms <= 0 or min(o.min_cue_ms, o.max_gap_ms, o.tail_tolerance_ms) < 0
            or not math.isfinite(o.max_cps) or o.max_cps <= 0):
        p.error('Duration and CPS must be positive; timing thresholds must not be negative.')
    if (o.portrait or o.web_compat) and not o.media:
        p.error('Orientation and codec checks require --media.')
    findings = []
    def add(level, code, message, cue=None, at=None):
        d = dict(level=level, code=code, message=message)
        if cue is not None:
            d.update(cue=cue)
        if at is not None:
            d.update(at_ms=at)
        findings.append(d)
    try:
        loc = Path(o.srt)
        if not loc.is_file() or loc.stat().st_size > 10*1024*1024:
            raise ValueError('Provide a regular SRT file of 10 MiB or less.')
        raw = loc.read_text(encoding='utf-8-sig')
        media = inspect_media(probe_media(o.media), o, add) if o.media else None
        end = media['duration_ms'] if media else o.duration_ms
        cues = audit_srt(raw, o, end, add)
    except (ValueError, OSError) as exc:
        print(f'Input error: {exc}', file=sys.stderr)
        return 2
    errors = sum(f['level']=='error' for f in findings)
    warnings = len(findings)-errors
    result = dict(version=VERSION, valid_cues=cues, duration_ms=end, media=media,
                  errors=errors, warnings=warnings, findings=findings)
    if o.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f'CutCheck | {cues} valid cues | {errors} errors | {warnings} warnings')
        if media:
            print(f"Video: {media['width']}x{media['height']} coded; {media['orientation']} display; "
                  f"{media['video_codec'] or 'no video'} / {media['audio_codec'] or 'no audio'}")
        for f in findings:
            where = f"cue {f['cue']}: " if 'cue' in f else ''
            print(f"{f['level'].upper():7} {f['code']}: {where}{f['message']}")
    return int(bool(errors or (o.strict and warnings)))


if __name__ == '__main__':
    sys.exit(run())
