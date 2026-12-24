"""Build the self-contained static toolkit; does not include the Python/FFmpeg workspace."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
FILES=('pdf-tools.js','pdf-worker.js','workspace-ux.js','hub.js','hub.css','image-tools.js','caption-tools.js','cutcheck-lite.js','utility-tools.js')

def build():
    docs=ROOT/'docs';docs.mkdir(exist_ok=True)
    shutil.copyfile(ROOT/'web'/'hub.html',docs/'index.html')
    for name in FILES:shutil.copyfile(ROOT/'web'/name,docs/name)
    shutil.copytree(ROOT/'web'/'vendor'/'qpdf',docs/'vendor'/'qpdf',dirs_exist_ok=True)
    (docs/'.nojekyll').write_text('',encoding='utf-8')
if __name__=='__main__':build()
