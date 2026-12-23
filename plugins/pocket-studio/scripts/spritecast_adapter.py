"""Run the optional SpriteCast plugin the studio way: drawings through Codex (ChatGPT login), 3D through the Tripo website.

    python spritecast_adapter.py <script.py> [args...]          run a SpriteCast script; its OpenAI image call is drawn by `codex exec`
    python spritecast_adapter.py tripo-rig CHAR.json DL.glb [--clips A=walk,B=idle]
                                                          a rigged GLB downloaded from tripo3d.ai -> <char>/rig/rig.glb, fixed
                                                          the way SpriteCast fixes its own Tripo rig (facing, bone names, feet)
    python spritecast_adapter.py draw OUT.png "prompt" [ref images...] [--size 1024x1024]
                                                          one Codex drawing outside SpriteCast (concepts, icons, portraits);
                                                          the refs are "image 1".. in order

<script.py> is a path, or a bare name (charpipe.py, isoprop.py...) found in the installed spritecast plugin.
No OpenAI API key is used: OPENAI_API_KEY is replaced by a placeholder, so a call this file does not catch fails instead of spending.
"""
import base64, glob, io, json, os, re, runpy, shutil, subprocess, sys, tempfile, threading, urllib.error, urllib.request
from pathlib import Path

EDITS = 'https://api.openai.com/v1/images/edits'
CODEX_HOME = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
CODEX_MODEL = os.environ.get('POCKET_STUDIO_CODEX_MODEL', 'gpt-6.3-astra')   # pinned: the user's config.toml model may not run on a ChatGPT login; needs codex-cli >= 0.177.1
_slots = threading.BoundedSemaphore(int(os.environ.get('POCKET_STUDIO_CODEX_PARALLEL', '2')))   # SpriteCast draws 6 at once; ChatGPT limits are tighter
_urlopen = urllib.request.urlopen


def script(name):
    if Path(name).is_file(): return Path(name).resolve()
    home = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude')
    found = glob.glob(str(home / 'plugins/cache/*/spritecast/*/skills/spritecast/scripts' / name))
    if not found: sys.exit(f'spritecast_adapter: {name} not found - install the plugin: claude plugin install spritecast@pocket-studio')
    return Path(max(found, key=os.path.getmtime))


def parse_multipart(body, ctype):
    """the form SpriteCast posts -> ({field: text}, [(filename, bytes)])"""
    b = re.search(r'boundary=([^;]+)', ctype).group(1).encode()
    fields, files = {}, []
    for part in body.split(b'--' + b)[1:-1]:
        head, _, data = part.strip(b'\r\n').partition(b'\r\n\r\n')
        name = re.search(rb'name="([^"]+)"', head).group(1).decode(); fn = re.search(rb'filename="([^"]*)"', head)
        if fn: files.append((fn.group(1).decode(), data))
        else: fields[name] = data.decode()
    return fields, files


def codex_draw(prompt, images, size):
    """one image from `codex exec` (its image_generation tool), resized to SpriteCast's WxH -> PNG bytes, or None"""
    from PIL import Image
    w, h = map(int, size.split('x'))
    shape = 'square' if w == h else 'landscape' if w > h else 'portrait'
    ask = (f'Use your image generation tool exactly once, with all {len(images)} attached images as input, and run no shell commands. '
           f'The attached images are "image 1" to "image {len(images)}" in the order given. Make a {shape} image ({w}x{h}). '
           f'Follow this request exactly:\n\n{prompt}')
    with tempfile.TemporaryDirectory() as tmp, _slots:
        args = [shutil.which('codex') or 'codex', 'exec', '--skip-git-repo-check', '--json', '-s', 'read-only', '-m', CODEX_MODEL]
        for i, (fn, data) in enumerate(images):
            p = Path(tmp) / f'{i + 1}-{Path(fn).name or "image.png"}'; p.write_bytes(data); args += ['-i', str(p)]
        r = subprocess.run(args, input=ask, capture_output=True, text=True, encoding='utf-8', timeout=900, cwd=tmp)
    thread = next((json.loads(l).get('thread_id') for l in r.stdout.splitlines() if '"thread.started"' in l), None)
    pngs = sorted(glob.glob(str(CODEX_HOME / 'generated_images' / str(thread) / '*.png')), key=os.path.getmtime) if thread else []
    if not pngs:
        print(f'  codex made no image (exit {r.returncode}, model {CODEX_MODEL}; set POCKET_STUDIO_CODEX_MODEL or update codex-cli): {(r.stderr.strip().splitlines() or [""])[-1][:300]}', flush=True); return None
    im = Image.open(pngs[-1]).convert('RGB')
    if im.size != (w, h): im = im.resize((w, h), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'PNG'); return buf.getvalue()


def urlopen(req, *a, **k):
    url = req.full_url if isinstance(req, urllib.request.Request) else str(req)
    if url == EDITS:
        fields, files = parse_multipart(req.data, req.get_header('Content-type'))
        png = codex_draw(fields['prompt'], files, fields['size'])
        if png is None:   # SpriteCast asks again on a 400 that says "safety", like an OpenAI refusal
            raise urllib.error.HTTPError(url, 400, 'codex', {}, io.BytesIO(b'codex made no image (safety check or failure) - asking again'))
        print(f'  drawn by Codex (ChatGPT plan, no API charge)', flush=True)
        return io.BytesIO(json.dumps({'data': [{'b64_json': base64.b64encode(png).decode()}], 'usage': {}}).encode())
    if url.startswith('https://api.openai.com/'): sys.exit(f'spritecast_adapter: {url} is not routed to Codex - refusing to call the paid API')
    return _urlopen(req, *a, **k)


def run(name, argv):
    path = script(name)
    os.environ['OPENAI_API_KEY'] = 'via-codex'   # SpriteCast checks the key exists; the paid API is never called with it
    urllib.request.urlopen = urlopen
    sys.path.insert(0, str(path.parent)); sys.argv = [str(path)] + argv
    runpy.run_path(str(path), run_name='__main__')


def tripo_rig(spec, glb, clips=''):
    sys.path.insert(0, str(script('charpipe.py').parent))
    import charpipe as CP, charlib as CL
    s, d = CP.load(spec)
    raw = d / 'rig/tripo.glb'; raw.parent.mkdir(parents=True, exist_ok=True); shutil.copy(glb, raw)
    if clips:
        names = dict(p.split('=') for p in clips.split(',')); js, bin_ = CL.read_glb(raw)
        for an in js.get('animations', []): an['name'] = names.get(an.get('name'), an.get('name'))
        CL.write_glb(raw, js, bin_)
    turn = round(CL.facing(raw) / 90) * 90 % 360   # the same three steps as charpipe.rig after Tripo's API download
    if turn: CL.turn_root(raw, raw, turn)
    got = CL.fix_tripo(raw, d / 'rig/named.glb'); feet = CL.plant_feet(d / 'rig/named.glb', d / 'rig/rig.glb')
    if missing := {'walk', 'idle'} - set(got):
        sys.exit(f'tripo-rig: the GLB has clips {list(got)}, needs {sorted(missing)} - name them with --clips "<clip>=walk,<clip>=idle"')
    print(f'tripo-rig: {d / "rig/rig.glb"}  clips {got}  turned {turn}°  feet corrected {feet}\n'
          f'next: python spritecast_adapter.py charpipe.py render {spec}')


def draw(out, prompt, refs, size='1024x1024'):
    if missing := [r for r in refs if not Path(r).is_file()]: sys.exit(f'draw: reference image not found: {missing[0]}')
    try: png = codex_draw(prompt, [(Path(r).name, Path(r).read_bytes()) for r in refs], size)
    except ImportError: sys.exit('draw: Pillow is missing - install it with: python -m pip install --user pillow')
    except FileNotFoundError: sys.exit('draw: the codex command is missing - install the Codex CLI and sign in with ChatGPT')
    if png is None: sys.exit('draw: Codex made no image - try again or reword the prompt')
    Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_bytes(png)
    print(f'draw: {out} (Codex, ChatGPT plan, no API charge)')


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == 'tripo-rig':
        a = sys.argv[2:]; clips = a[a.index('--clips') + 1] if '--clips' in a else ''
        tripo_rig(a[0], a[1], clips)
    elif sys.argv[1] == 'draw':
        a = sys.argv[2:]; size = '1024x1024'
        if '--size' in a:
            i = a.index('--size')
            if i + 1 >= len(a): sys.exit(__doc__)  # `--size` with no value
            size = a[i + 1]; del a[i:i + 2]
        if len(a) < 2: sys.exit(__doc__)
        draw(a[0], a[1], a[2:], size)
    else: run(sys.argv[1], sys.argv[2:])
