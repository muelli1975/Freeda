"""Drive the extracted Linux binary under X11. No import from the source GUI."""
from pathlib import Path
import hashlib
import json
import re
import subprocess as sp
import sys
import time

from PIL import ImageGrab

exe = Path(sys.argv[1]).resolve()
out = Path('help-evidence').resolve()
out.mkdir(exist_ok=True)
screen = ImageGrab.grab().size
assert screen == (1366, 768)
assert json.loads((exe.parent/'BUILD_INFO.json').read_text())['commit'] == sys.argv[2]
print('Freeda executable',hashlib.sha256(exe.read_bytes()).hexdigest(),screen,flush=True)


def x(*args):
    return sp.check_output(['xdotool',*map(str,args)], text=True, timeout=5).strip()


def find(title):
    # Read UTF-8 titles through _NET_WM_NAME. Legacy WM_NAME searches
    # can miss an en dash or umlauts on X11 even when the window is active.
    clients = sp.check_output(['xprop','-root','_NET_CLIENT_LIST'], text=True, timeout=5)
    ids = []
    for token in clients.replace(',', ' ').split():
        if token.startswith('0x'):
            client = str(int(token, 16))
            try:
                actual = x('getwindowname',client)
            except sp.CalledProcessError:
                continue  # Window closed while it was enumerated.
            if actual == title:
                ids.append(client)
    assert len(ids) <= 1, (title,ids)
    return ids[0] if ids else None


def wait(fn):
    deadline = time.monotonic()+15
    while time.monotonic()<deadline:
        assert process.poll() is None
        value = fn()
        if value:
            return value
        time.sleep(.05)
    raise AssertionError(('Desktop timeout',x('getactivewindow','getwindowname')))


def bounds(window):
    # xdotool may double-count the frame offsets of a reparented window.
    box = sp.check_output(['xwininfo','-id',window], text=True, timeout=5)
    def field(name):
        return int(re.search(r'^\s*'+name+r':\s+(-?[0-9]+)', box, re.M).group(1))
    left, top = field('Absolute upper-left X'), field('Absolute upper-left Y')
    w, h = field('Width'), field('Height')
    print('CLIENT',window,left,top,w,h,flush=True)
    assert left >= 0 and top >= 0 and left+w <= screen[0] and top+h <= screen[1], box
    return w,h


for language, title in [('de','Tastenkürzel'),('en','Keyboard shortcuts')]:
    (exe.parent/'settings.json').write_text(json.dumps({'language':language}))
    process = sp.Popen([str(exe)],cwd=exe.parent)
    try:
        main = wait(lambda:find('Freeda – 1.4'))
        wait(lambda:x('getactivewindow') == main)
        time.sleep(.6)
        w,h = bounds(main)
        ImageGrab.grab().save(out/(language+'-main.png'))
        for index, way in enumerate(['F1','click','F1','click']):
            assert not find(title)
            if way == 'F1':
                x('key','F1')
            else:
                x('mousemove','--window',main,w-90,h-40)
                time.sleep(.12)
                x('click','1')
            guide = wait(lambda:find(title))
            wait(lambda:x('getactivewindow') == guide)
            time.sleep(.15)
            assert x('getwindowname',guide)==title
            print('GUIDE',language,index,way,guide,bounds(guide),flush=True)
            ImageGrab.grab().save(out/f'{language}-{index}.png')
            x('key','Escape')
            wait(lambda:not find(title) and x('getactivewindow') == main)
            assert bounds(main) == (w,h)
        x('key','alt+F4')
        assert process.wait(timeout=12) == 0
    finally:
        if process.poll() is None:
            ImageGrab.grab().save(out/(language+'-error.png'))
            process.terminate()
            process.wait(timeout=10)
