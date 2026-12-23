"""Optional, local signal-level check; deliberately not a transcription tool."""
import math
import re
import shutil
import subprocess
from cutcheck import TIMING, ms, probe_media

def intervals(log, end_ms):
    result=[]; start=None
    for row in log.splitlines():
        if 'silencedetect' not in row:continue
        for key,value in re.findall(r'silence_(start|end):\s*([-+\d.eE]+)',row):
            n=float(value)
            if not math.isfinite(n):continue
            value=max(0,min(end_ms,round(n*1000)))
            if key=='start':start=value
            elif start is not None:
                if value-start>=1999:result.append([start,value])
                start=None
    if start is not None and end_ms-start>=1999:result.append([start,end_ms])
    return result

def measure(file):
    exe=shutil.which('ffmpeg')
    if not exe:raise ValueError('Deep audio check needs FFmpeg. The basic audit still works without it.')
    d=probe_media(file)
    try: duration=float(d.get('format',{}).get('duration'))
    except (ValueError,TypeError):raise ValueError('Cannot determine export length for the audio check.')
    if not (0<duration<=300):raise ValueError('The optional audio check supports exports up to five minutes.')
    streams=[a for a in d.get('streams',[]) if a.get('codec_type')=='audio']
    if not streams:raise ValueError('No audio track to scan. Review the basic audit instead.')
    stream=next((a for a in streams if a.get('disposition',{}).get('default')),streams[0])
    try:
        p=subprocess.run([exe,'-nostdin','-hide_banner','-nostats','-loglevel','info','-protocol_whitelist','file',
            '-format_whitelist','mov,matroska,webm','-i',str(file),'-map','0:'+str(int(stream['index'])),
            '-vn','-sn','-dn','-af','silencedetect=n=-50dB:d=2','-f','null','-'],capture_output=True,timeout=60)
    except subprocess.TimeoutExpired as e:raise ValueError('Audio scan timed out; the basic audit is still available.') from e
    if p.returncode:raise ValueError('FFmpeg could not decode this audio track.')
    return {'ranges':intervals(p.stderr.decode('utf-8',errors='replace'),round(duration*1000)),
            'audio_stream':int(stream['index']),'threshold_db':-50,'minimum_ms':2000}

def speech_like_intersections(text, ranges):
    if not isinstance(ranges,list) or len(ranges)>300:raise ValueError('Invalid audio intervals.')
    spans=[]
    for i,chunk in enumerate(re.split(r'\n[ \t]*\n+',text.strip().replace('\r\n','\n').replace('\r','\n')),1):
        lines=chunk.splitlines()
        if lines and lines[0].lstrip('\ufeff').strip().isdecimal():lines=lines[1:]
        m=TIMING.fullmatch(lines[0].strip()) if lines else None
        if not m:continue
        # Do not treat a standalone sound direction or music symbols as dialogue.
        words=re.sub(r'<[^>]*>|\[[^\]]*\]|\([^)]*\)|[♪♫♬]',' ',' '.join(lines[1:]))
        if any(c.isalpha() or c.isdigit() for c in words):
            spans.append((ms(m.groups()[:4]),ms(m.groups()[4:]),i))
    out=[]
    for r in ranges:
        if not isinstance(r,list) or len(r)!=2 or any(type(v)!=int or v<0 for v in r):raise ValueError('Invalid audio interval.')
        a,b=r
        if b<=a:raise ValueError('Invalid audio interval.')
        cues=[i for left,right,i in spans if min(right,b)-max(left,a)>=250]
        if cues:out.append((a,b,cues))
    return out
