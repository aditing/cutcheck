"""Non-destructive subtitle mapping for a single contiguous source excerpt."""
import re
import math
import html
from types import SimpleNamespace
from audio_review import speech_like_intersections
from cutcheck import TIMING, TAGS, VERSION, ms, audit_srt

LIMIT = 2 * 1024 * 1024
MAX_BLOCKS = 5000
MAX_MS = 7 * 24 * 3600 * 1000


def clock(t):
    h, t = divmod(t, 3600000)
    m, t = divmod(t, 60000)
    s, t = divmod(t, 1000)
    return f'{h:02}:{m:02}:{s:02},{t:03}'


def time_value(value):
    """Whole ms or HH:MM:SS.mmm. Deliberately reject HH:MM:SS:FF."""
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError('Enter whole milliseconds or HH:MM:SS.mmm.')
    val = str(value).strip()
    if re.fullmatch(r'[0-9]{1,10}', val):
        num = int(val)
    else:
        m = re.fullmatch(r'([0-9]{2,3}):([0-5][0-9]):([0-5][0-9])[.,]([0-9]{3})', val)
        if not m:
            raise ValueError('Use whole milliseconds or HH:MM:SS.mmm (not frame-based timecode).')
        num = ms(m.groups())
    if num > MAX_MS:
        raise ValueError('Time value exceeds the seven-day review limit.')
    return num


def blocks(raw):
    if not isinstance(raw,str) or len(raw.encode('utf-8')) > LIMIT:
        raise ValueError('Use a UTF-8 SRT of 2 MiB or less in the interface.')
    normal = raw.lstrip('\ufeff').replace('\r\n','\n').replace('\r','\n').strip()
    chunks = re.split(r'\n[ \t]*\n+',normal) if normal else []
    if len(chunks)>MAX_BLOCKS:
        raise ValueError('Use a track of 5,000 cues or fewer in the interface.')
    return chunks


def rebase(raw, source_in, length):
    start, duration = time_value(source_in), time_value(length)
    if not duration:
        raise ValueError('Clip duration must be greater than zero.')
    end = start+duration
    chunks=blocks(raw)
    if not chunks:
        raise ValueError('No cues in this SRT.')
    output, sample = [], []
    count = {'kept':0,'clipped':0,'excluded':0}
    for index,chunk in enumerate(chunks,1):
        lines=chunk.split('\n')
        if lines[0].strip().isdecimal():
            lines=lines[1:]
        match=TIMING.fullmatch(lines[0].strip()) if lines else None
        if not match or not lines[1:] or not ''.join(lines[1:]).strip():
            raise ValueError(f'Cue {index}: missing text or ambiguous timestamp. Run the audit first.')
        if any('-->' in t and TIMING.fullmatch(t.strip()) for t in lines[1:]):
            raise ValueError(f'Cue {index}: two time ranges in one block. Add a blank line between cues.')
        a,b=ms(match.groups()[:4]),ms(match.groups()[4:])
        if a>=b:
            raise ValueError(f'Cue {index}: end must be after start.')
        left,right=max(a,start),min(b,end)
        item={'source_cue':index,'old_start':a,'old_end':b}
        if left>=right:
            action='excluded'
        else:
            action='clipped' if left>a or right<b else 'kept'
            x,y=left-start,right-start
            item.update(new_start=x,new_end=y)
            output.append(f"{len(output)+1}\n{clock(x)} --> {clock(y)}\n"+'\n'.join(lines[1:]))
        count[action]+=1
        item['action']=action
        sample.append(item)
    return ('\n\n'.join(output)+'\n' if output else ''),count,sample


def checked_media(ob):
    if ob is None:
        return None
    if not isinstance(ob,dict):
        raise ValueError('Invalid media summary. Select the export again.')
    out={k:ob.get(k) for k in ('duration_ms','width','height','rotation_deg','sample_aspect_ratio','orientation','video_codec','audio_codec','audio_tracks','display_width','display_height','avg_fps','audio_sample_rate','audio_channels')}
    for key in ('width','height','audio_tracks','duration_ms'):
        if out[key] is not None and (type(out[key])!=int or out[key]<0):
            raise ValueError('Invalid media summary.')
    for key in ('display_width','display_height','avg_fps'):
        value=out[key]
        if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or value<=0):
            raise ValueError('Invalid media summary.')
    for key in ('audio_sample_rate','audio_channels'):
        value=out[key]
        if value is not None and (type(value)!=int or value<=0):
            raise ValueError('Invalid media summary.')
    # Limit media strings to fixed technical metadata; avoid report path/content injection.
    for key in ('video_codec','audio_codec','sample_aspect_ratio'):
        value=out[key]
        if value is not None and (not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_./:-]{1,40}',value)):
            raise ValueError('Invalid media summary.')
    if out['orientation'] not in ('portrait','landscape','square','unknown'):
        raise ValueError('Invalid media orientation.')
    return out


# Common delivery canvases, not platform policies or compatibility guarantees.
TARGETS={'vertical_1080':(1080,1920),'horizontal_1080':(1920,1080),'square_1080':(1080,1080)}
FPS_TARGETS={'23.976':24000/1001,'24':24,'25':25,'29.97':30000/1001,'30':30,'50':50,'59.94':60000/1001,'60':60}

def delivery_checks(media, profile, fps, add):
    if profile not in ('',*TARGETS) or fps not in ('',*FPS_TARGETS):
        raise ValueError('Choose a supported delivery target.')
    if (profile or fps) and not media:
        add('warning','delivery_unavailable','Choose a video to check its selected delivery target.')
        return
    if profile:
        w,h=TARGETS[profile]
        dw,dh=media['display_width'],media['display_height']
        if dw is None or dh is None:
            add('warning','delivery_dimensions_unknown','Cannot verify displayed dimensions.')
        elif abs(dw-w)>0.01 or abs(dh-h)>0.01:
            add('warning','delivery_dimensions',f'Display is {dw:g}×{dh:g}; selected target is {w}×{h}.')
    if fps:
        actual=media['avg_fps']
        if actual is None:
            add('warning','delivery_fps_unknown','Average frame rate unavailable.')
        elif abs(actual-FPS_TARGETS[fps])>0.005:
            add('warning','delivery_fps',f'Average rate is {actual:.3f} fps; selected target is {fps} fps.')

def caption_exports(raw):
    """Plain-text exports of an already audited, valid SRT. No in-place writes."""
    vtt=['WEBVTT']; transcript=[]
    for chunk in blocks(raw):
        lines=chunk.split('\n')
        if lines[0].strip().isdecimal():
            lines=lines[1:]
        m=TIMING.fullmatch(lines[0].strip())
        # Reject ambiguous embedded timing; no accidental conversion of two cue ranges.
        if not m or any(TIMING.fullmatch(line.strip()) for line in lines[1:]):
            return None
        text='\n'.join(TAGS.sub('',line) for line in lines[1:])
        if not text.strip():
            return None
        start,end=ms(m.groups()[:4]),ms(m.groups()[4:])
        vtt.append(clock(start).replace(',','.')+' --> '+clock(end).replace(',','.')+'\n'+html.escape(text,quote=False))
        transcript.append(text)
    return {'vtt':'\n\n'.join(vtt)+'\n','transcript':'\n\n'.join(transcript)+'\n'}

def analyze(payload):
    if not isinstance(payload,dict):
        raise ValueError('Expected a JSON object.')
    text=payload.get('srt')
    media=checked_media(payload.get('media'))
    is_rebase=payload.get('mode')=='rebase'
    has_captions=text is not None
    if has_captions:
        blocks(text)
    elif not media or is_rebase:
        raise ValueError('Choose a subtitle track for caption tools, or select a video for export-only review.')
    duration=payload.get('duration')
    if duration in ('',None):
        duration=media.get('duration_ms') if media else None
    if duration is not None:
        duration=time_value(duration)
        if duration<=0:
            raise ValueError('Duration must be positive.')
    counts,details=None,None
    if is_rebase:
        if duration is None:
            raise ValueError('Choose the trimmed export or enter the target clip duration.')
        text, counts, details = rebase(text,payload.get('inpoint'),duration)
    findings=[]
    def add(level,code,message,cue=None,at=None):
        x=dict(level=level,code=code,message=message)
        if cue is not None:x['cue']=cue
        if at is not None:x['at_ms']=at
        findings.append(x)
    if media:
        if not media.get('video_codec'): add('error','no_video','No video track.')
        if not media['audio_tracks']: add('warning','no_audio','No audio track; confirm silence is intentional.')
        if media['duration_ms'] is None: add('warning','unknown_duration','Cannot check against measured video duration.')
        if payload.get('portrait') and media['orientation']!='portrait':
            add('warning','check_orientation','Display is '+media['orientation']+'; portrait requested.')
        if payload.get('web_compat') and media.get('video_codec') not in (None,'h264'):
            add('warning','video_codec','Video is not H.264; check the intended player.')
        if payload.get('web_compat') and media.get('audio_codec') not in (None,'aac'):
            add('warning','audio_codec','Audio is not AAC; check the intended player.')
        if media['duration_ms'] and duration is not None and abs(media['duration_ms']-duration)>1:
            add('warning','duration_mismatch','Entered duration differs from measured video length. Caption bounds use the measured export.')
    profile=payload.get('delivery_profile','')
    fps=payload.get('delivery_fps','')
    if not isinstance(profile,str) or not isinstance(fps,str):
        raise ValueError('Choose a supported delivery target.')
    delivery_checks(media,profile,fps,add)
    try:
        opts=SimpleNamespace(max_cps=float(payload.get('max_cps',20)),min_cue_ms=int(payload.get('min_cue_ms',250)),
                             max_gap_ms=0,tail_tolerance_ms=0,max_lines=int(payload.get('max_lines',0)),max_line_chars=int(payload.get('max_line_chars',0)))
        if not (0<opts.max_cps<=1000 and 0<=opts.min_cue_ms<=60000 and 0<=opts.max_lines<=20 and 0<=opts.max_line_chars<=1000):
            raise ValueError
    except (TypeError,ValueError):
        raise ValueError('Pace must be between 0 and 1000 and minimum duration between 0 and 60000 ms; line limits must be 0–20 lines and 0–1000 characters.')
    target=(media.get('duration_ms') if media else None) or duration
    valid=audit_srt(text,opts,target,add) if has_captions else 0
    sound=payload.get('sound')
    if sound is not None:
        if not isinstance(sound,dict):raise ValueError('Invalid audio analysis.')
        for a,b,cs in speech_like_intersections(text or '',sound.get('ranges')):
            add('warning','quiet_during_caption',f'{(b-a)/1000:.1f}s of near-silence overlaps speech-like text; listen to this part.',cs[0],a)
        if not has_captions:
            for a,b in sound['ranges']:
                add('warning','quiet_audio',f'{(b-a)/1000:.1f}s of near-silence in the export; confirm it is intentional.',at=a)
                findings[-1]['end_ms']=b
    errors=sum(f['level']=='error' for f in findings)
    exports=caption_exports(text) if has_captions and valid and not errors and payload.get('export_captions') is True else None
    return {'caption_checked':has_captions,'caption_exports':exports,'delivery_target':{'profile':profile,'fps':fps},
            'audio_checked':sound is not None,'version':VERSION,'valid_cues':valid,'duration_ms':target,'media':media,
            'errors':errors,'warnings':sum(f['level']=='warning' for f in findings),
            'findings':findings,'counts':counts,'offset_ms':time_value(payload.get('inpoint')) if is_rebase else None,
            'clip_length_ms':duration,'details':details,'output':text if is_rebase and text else None}
