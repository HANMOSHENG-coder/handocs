"""Validate the freshly installed Windows node using a synthetic JPEG only."""
import base64
import io
import os
from pathlib import Path
import sys


def check():
    app = Path(sys.argv[1]).resolve()
    ready = Path(sys.argv[2]).resolve()
    sys.path.insert(0, str(app))
    import p6_worker as worker
    worker.runtime.verify_runtime(ready)
    import site
    site.main()
    worker.network_guard(('127.0.0.1', 1))
    from PIL import Image, ImageDraw, ImageFont

    img=Image.new('RGB',(1120,960),'white')
    font=ImageFont.truetype(str(Path(os.environ['SystemRoot'])/'Fonts/arial.ttf'),56)
    draw=ImageDraw.Draw(img)
    for i, line in enumerate(('HanDocs','Record 730001','Solar energy report','Inspection 730001')):
        draw.text((80,90+160*i),line,fill='black',font=font)
    jpeg=io.BytesIO()
    img.save(jpeg,format='JPEG',quality=94)
    with worker.runtime.model_home(ready/'models-data') as home:
        worker.runtime.configure(home)
        value=worker.recognize(dict(page=1,pages=1,image=base64.b64encode(jpeg.getvalue()).decode('ascii')))
        if '730001' not in value.replace(' ',''):
            raise RuntimeError('OCR mismatch: '+value[:300])
        print('Windows node CPU OCR passed. Synthetic ID 730001')


if __name__ == '__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    check()
