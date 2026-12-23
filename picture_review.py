"""Opt-in short-export review. Uses decoder presentation time, not guessed frame rate."""
import re
import shutil
import subprocess
import threading
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from cutcheck import probe_media

MAX_SECONDS = 300
MAX_FRAMES = 18000
MAX_PIXELS = 4096 * 2160
TIMEOUT = 90
LOG_LIMIT = 20 * 1024 * 1024
MAX_FINDINGS = 300
NUMBER = r'[-+0-9.eE]+'

def millis(value):
    try:
        n = Decimal(str(value))
        if not n.is_finite() or abs(n)>86400: raise ValueError
        return int((n*1000).to_integral_value(rounding=ROUND_HALF_UP))
    except (ValueError,InvalidOperation):
        raise ValueError('Unsupported frame timing; no picture result was produced.')

def read_limited(args):
    """Drain diagnostic output with an explicit cap, including on Windows."""
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    chunks=bytearray(); over=threading.Event()
    def collect():
        while True:
            block=proc.stdout.read(32768)
            if not block: break
            if len(chunks)+len(block)>LOG_LIMIT:
                over.set();proc.kill();break
            chunks.extend(block)
    thread=threading.Thread(target=collect,daemon=True);thread.start()
    try:
        try:code=proc.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill();proc.wait()
            raise ValueError('Picture scan exceeded its time limit. No complete picture result.')
        thread.join()
        if over.is_set():raise ValueError('Picture scan reached its diagnostic limit. No complete picture result.')
        if code:raise ValueError('FFmpeg could not decode the entire selected video with the required filters.')
        return chunks.decode('utf-8','replace')
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
        thread.join();proc.stdout.close()

def parse_output(log,stream_duration=None):
    pts=[];last_span=None;events=[];origin=None
    for row in log.splitlines():
        if 'Parsed_showinfo_' in row:
            m=re.search(r'\bn:\s*(\d+)\s+pts:\s*-?\d+\s+pts_time:('+NUMBER+r')',row)
            if m:
                t=millis(m[2]);origin=t if origin is None else origin;t-=origin
                if int(m[1])!=len(pts) or (pts and t<=pts[-1]) or t<0:
                    raise ValueError('Non-monotonic or sub-millisecond picture timestamps are unsupported.')
                pts.append(t)
                if len(pts)>MAX_FRAMES or t>=MAX_SECONDS*1000:
                    raise ValueError('Picture scan exceeds the five-minute or 18,000-frame limit.')
                d=re.search(r'\bduration_time:('+NUMBER+r')',row)
                last_span=millis(d[1]) if d else None
        if 'Parsed_metadata_' in row:
            m=re.search(r'\blavfi\.(black_start|black_end|freezedetect\.freeze_start|freezedetect\.freeze_end)=('+NUMBER+r')\s*$',row)
            if m:events.append((m[1],millis(m[2])))
    if not pts or pts[0]!=0:raise ValueError('Could not verify a complete zero-based picture timeline.')
    if last_span and last_span>0: end=pts[-1]+last_span
    elif stream_duration and stream_duration>pts[-1]:end=stream_duration
    else:raise ValueError('The last frame duration is unknown. No complete picture result.')
    if not 0<end<=MAX_SECONDS*1000:raise ValueError('Picture scan exceeds the five-minute limit.')
    if stream_duration and abs(end-stream_duration)>10:
        raise ValueError('Decoded picture duration differs from the video stream. Check it in your editor.')
    spans=[];open_={'black':None,'freeze':None}
    for key,t in events:
        k='black' if key.startswith('black') else 'freeze'
        if not 0<=t<=end:raise ValueError('Inconsistent picture event timestamp.')
        if key.endswith('start'):
            if open_[k] is not None:raise ValueError('Incomplete picture event pair.')
            open_[k]=t
        else:
            a=open_[k]
            if a is None or t<a:raise ValueError('Incomplete picture event pair.')
            if t>a:spans.append((k,a,t))
            open_[k]=None
    for k,a in open_.items():
        if a is not None and a<end:spans.append((k,a,end))
    findings=[]
    for kind,a,b in sorted(spans,key=lambda x:(x[1],x[0])):
        seconds=(b-a)/1000
        if kind=='black':
            if a==0 and b==end:code='all_black_picture';msg=f'The whole {seconds:.3f}s video track is near-black. Check the picture.'
            elif b==end:code='trailing_black';msg=f'Check ending: {seconds:.3f}s of near-black reaches the last video frame. May be an intentional fade.'
            elif a==0:code='leading_black';msg=f'The first {seconds:.3f}s is near-black. Check whether the opening is intentional.'
            else:code='black_interval';msg=f'Near-black picture for {seconds:.3f}s. Check the cut or intentional fade.'
        else:
            if any(x=='black' and l<=a and r>=b for x,l,r in spans):continue
            code='frozen_picture';msg=f'Little picture change for {seconds:.3f}s. A still title or locked-off shot can be intentional.'
        findings.append(dict(level='warning',code=code,at_ms=a,end_ms=b,message=msg))
        if len(findings)>MAX_FINDINGS:raise ValueError('Over 300 picture findings. Inspect a shorter export; no complete result.')
    return {'findings':findings,'coverage':dict(start_ms=0,end_ms=end,frames=len(pts),complete=True,
              proxy_max_edge=480,freeze_min_ms=1500,black_pixel_ratio=0.98,black_luma_threshold=0.05)}

def measure_picture(file):
    exe=shutil.which('ffmpeg')
    if not exe:raise ValueError('Install FFmpeg to run the optional picture scan.')
    path=Path(file).resolve(strict=True)
    if not path.is_file() or not 0<path.stat().st_size<=256*1024*1024:raise ValueError('Use a local video of up to 256 MiB.')
    d=probe_media(path);streams=[s for s in d.get('streams',[]) if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')]
    if not streams:raise ValueError('No video track to scan.')
    stream=next((s for s in streams if s.get('disposition',{}).get('default')),streams[0])
    w,h=stream.get('width'),stream.get('height')
    if not (isinstance(w,int) and isinstance(h,int) and 2<=w<=4096 and 2<=h<=4096 and w*h<=MAX_PIXELS):
        raise ValueError('Picture scan supports up to 4096 × 2160 pixels (either orientation).')
    raw=stream.get('duration');stream_duration=millis(raw) if raw not in (None,'N/A') else None
    length=stream_duration
    if not length:
        raw=d.get('format',{}).get('duration')
        length=millis(raw) if raw not in (None,'N/A') else None
    if not length or not 0<length<=MAX_SECONDS*1000:raise ValueError('Picture scan needs a known duration of five minutes or less.')
    # Multiple track start offsets need a presentation mapping not handled by this preview.
    s0=stream.get('start_time');f0=d.get('format',{}).get('start_time')
    if s0 not in (None,'N/A') and f0 not in (None,'N/A') and abs(millis(s0)-millis(f0))>2:
        raise ValueError('Nonzero video-to-container start offset; use the editor timeline instead.')
    vf='showinfo=checksum=0,setpts=PTS-STARTPTS,scale=480:480:force_original_aspect_ratio=decrease:force_divisible_by=2,format=yuv420p,metadata=mode=delete,blackdetect=d=0:pic_th=0.98:pix_th=0.05,freezedetect=n=-50dB:d=1.5,metadata=mode=print'
    cmd=[exe,'-nostdin','-hide_banner','-nostats','-loglevel','info','-xerror','-err_detect','explode','-threads','2','-filter_threads','1','-max_pixels',str(MAX_PIXELS),
         '-protocol_whitelist','file','-format_whitelist','mov,matroska,webm','-i',str(path),'-map','0:'+str(int(stream['index'])),
         '-an','-sn','-dn','-vf',vf,'-fps_mode','passthrough','-frames:v',str(MAX_FRAMES+1),'-f','null','-']
    return parse_output(read_limited(cmd),stream_duration)
