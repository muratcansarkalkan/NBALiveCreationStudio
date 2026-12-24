# SPDX-License-Identifier: GPL-3.0-only
"""Logo creation for NBA Live 2005 through 08; fixed-size texture replacement."""
from dataclasses import dataclass, replace
from pathlib import Path
from datetime import datetime
import hashlib
import io
import re
import shutil
import struct
import numpy as np
from PIL import Image
from . import ea, logo07
from .assets import atomic_write, find_case

BASES = Path(__file__).with_name('data') / 'logo_bases'

@dataclass(frozen=True)
class LogoType:
    game: str
    key: str
    label: str
    relative: str
    @property
    def path(self): return BASES / self.relative
    @property
    def code_length(self): return 4 if self.key == 'trans' else 2

COMMON = [('medium','Medium','logos~medium~aq.big'), ('wordmark','Wordmark','logos~wordmark~aq.big'), ('schedule','Schedule','schedule~sched_aq.big')]
SPECIFIC = {
 '05': [('large_l','Large — Left','logos~large~aq_l.big'),('large_r','Large — Right','logos~large~aq_r.big'),('overlays','Overlay','logos~overlays~aq.big'),('port_lrg','Portrait Large','logos~port_lrg~aq.big'),('trans','Transition FSH','aqaq_trans.fsh')],
 '06': [('large','Large','logos~large~aq_l.big'),('jsel','Jersey Selection','logos~large~aq_jsel.big'),('overlays','Overlay','logos~overlays~aq.big'),('pause','Pause','logos~pause~aq.big'),('port_lrg','Portrait Large','logos~port_lrg~aq.big')]
}

def logo_types(game):
    if game in logo07.LAYOUTS:
        return [LogoType(game,k,l,f'{game}/{n}') for k,l,n in logo07.LAYOUTS[game]]
    if game not in SPECIFIC: raise ea.AssetError('Unsupported game for logo creation.')
    folder = '2005' if game == '05' else '06'
    return [LogoType(game,k,l,f'{folder}/{n}') for k,l,n in SPECIFIC[game]] + [LogoType(game,k,l,f'both/{n}') for k,l,n in COMMON]

@dataclass(frozen=True)
class TextureLayout:
    member: str
    offset: int
    payload: int
    width: int
    height: int
    fmt: int
    length: int


def _base(spec, data=None):
    if data is None: data = spec.path.read_bytes()
    entries = ea.unpack_big(data) if spec.path.suffix == '.big' else {spec.path.name:data}
    fshs = [(name,payload) for name,payload in entries.items() if name.lower().endswith('.fsh')]
    if len(fshs) != 1: raise ea.AssetError('The logo base must have exactly one FSH member.')
    name,fsh = fshs[0]; r = ea.Reader(fsh)
    if fsh[:4] != b'ShpF' or r.be32(8) != 1: raise ea.AssetError('Unsupported logo base FSH layout.')
    offset,size = r.unpack('>II',16); r.check(offset,size)
    raw,flags = r.unpack('<HH',offset); header,pixels = r.unpack('<II',offset+8); width,height = r.unpack('<II',offset+24)
    fmt = raw & 0x7f
    if flags or fmt not in (0x7d,0x61) or header < 32: raise ea.AssetError('Unsupported logo base texture encoding.')
    length = width*height*4 if fmt == 0x7d else ((width+3)//4)*((height+3)//4)*16
    if length > pixels or header+pixels > size: raise ea.AssetError('Logo base texture is truncated.')
    r.check(offset+header,length)
    ea.parse_fsh(fsh)
    return data,entries,TextureLayout(name,offset,offset+header,width,height,fmt,length)


def dimensions(spec):
    t = _base(spec)[2]
    return t.width,t.height


def read_png(path, size):
    path = Path(path)
    with path.open('rb') as stream:
        if stream.read(8) != b'\x89PNG\r\n\x1a\n': raise ea.AssetError('Choose a PNG image.')
    with Image.open(path) as image:
        if image.format != 'PNG' or getattr(image,'n_frames',1) != 1: raise ea.AssetError('Choose a single-frame PNG image.')
        if image.size != size: raise ea.AssetError(f'PNG must be exactly {size[0]}×{size[1]} pixels; selected image is {image.width}×{image.height}. No resizing is applied.')
        image.load()
        return np.array(image.convert('RGBA'),dtype=np.uint8)


def _encode(rgba, fmt):
    if fmt == 0x7d: return rgba[:,:,[2,1,0,3]].tobytes()
    stream = io.BytesIO()
    Image.fromarray(rgba).save(stream,format='DDS',pixel_format='DXT3')
    dds = stream.getvalue()
    if dds[:4] != b'DDS ' or dds[84:88] != b'DXT3': raise ea.AssetError('Pillow did not produce the required DXT3 image.')
    return dds[128:]

@dataclass(frozen=True)
class BuiltLogo:
    name: str
    data: bytes
    spec: LogoType
    size: tuple
    source_digest: str
    preview: object
    companion: "BuiltLogo | None" = None

    @property
    def outputs(self):
        return (self, self.companion) if self.companion else (self,)


def output_specs(spec):
    if spec.game in logo07.LAYOUTS and spec.key == 'port_lrg':
        return (spec, replace(spec, key='port_lrg_p', relative=spec.relative[:-4]+'_p.big'))
    return (spec,)


def build_logo(spec, code, png):
    code = str(code).strip().lower()
    if not re.fullmatch('[a-z0-9]{'+str(spec.code_length)+'}',code): raise ea.AssetError(f'Team asset code must be exactly {spec.code_length} ASCII letters/digits.')
    rgba = read_png(png,dimensions(spec))
    outputs = [_build_texture(item,code,rgba) for item in output_specs(spec)]
    return replace(outputs[0],companion=outputs[1]) if len(outputs)==2 else outputs[0]


def _build_texture(spec, code, rgba):
    original,entries,t = _base(spec)
    if rgba.shape[:2] != (t.height,t.width):
        raise ea.AssetError('Companion texture dimensions do not match.')
    encoded = _encode(rgba,t.fmt)
    if len(encoded) != t.length: raise ea.AssetError('Encoded texture size does not match the base.')
    fsh = bytearray(entries[t.member]);fsh[t.payload:t.payload+t.length] = encoded
    # Preserve headers, trailing bytes, compression type and all non-pixel FSH data.
    ea.parse_fsh(bytes(fsh))
    if spec.key == 'trans':
        data = bytes(fsh); name = code+'_trans.fsh'
        preview = ea.Rendered(ea.parse_fsh(data)[0].rgba,'512×512 · transition texture · DXT3')
    else:
        data = bytearray(original); name = spec.path.name.replace('aq',code)
        directory_at = 16
        for entry in ea.archive_entries(original):
            name_at = directory_at+8; directory_at = original.index(0,name_at)+1
            new_name = entry.name.replace('aq',code)
            if len(new_name) != len(entry.name): raise ea.AssetError('Internal logo name length changed.')
            data[name_at:directory_at-1] = new_name.encode('ascii')
            payload = entries[entry.name]
            if entry.name == t.member: payload = bytes(fsh)
            elif entry.name.lower().endswith('.ebo'):
                # Rename complete EBO asset-name strings, never arbitrary occurrences
                # of aq in binary fields or texture pixels.
                stem = Path(entry.name).stem
                token = (stem+'1\0').encode('ascii')
                matches = [m for m in re.finditer(re.escape(token),payload) if m.start()==0 or payload[m.start()-1]==0]
                if len(matches) != 1: raise ea.AssetError('Logo base EBO asset reference is ambiguous.')
                at = matches[0].start(); replacement = (stem.replace('aq',code)+'1\0').encode('ascii')
                payload = payload[:at]+replacement+payload[at+len(token):]
            if len(payload) != entry.size: raise ea.AssetError('Logo member changed size unexpectedly.')
            data[entry.offset:entry.offset+entry.size] = payload
        data = bytes(data)
        ea.unpack_big(data)
        # Validate the composed package before it can be installed.
        preview = ea.render_big(data)
    return BuiltLogo(name,data,spec,(t.width,t.height),hashlib.sha256(original).hexdigest(),preview)


def install_logo(store, built):
    """Keep the original primary path/backup return value."""
    return install_outputs(store, built)[0]


def install_outputs(store, built):
    """Roll back the primary portrait if its companion cannot be saved."""
    saved = []
    try:
        for output in built.outputs:
            saved.append(_install_one(store, output))
    except Exception:
        for target, backup in reversed(saved):
            if backup:
                atomic_write(target, backup.read_bytes())
            else:
                target.unlink()
        raise
    return saved


def _install_one(store, built):
    """Always install into game/nba, with backup and atomic replacement."""
    root = store.game_dir.resolve()
    nba = find_case(root,'nba') or root/'nba'
    if not nba.resolve().is_relative_to(root): raise ea.AssetError('The nba folder resolves outside the game directory.')
    if nba.exists() and not nba.is_dir(): raise ea.AssetError('The nba path is not a directory.')
    existing = find_case(nba,built.name) if nba.exists() else None
    target = existing or nba/built.name
    if not target.resolve().is_relative_to(root): raise ea.AssetError('Logo destination resolves outside the game directory.')
    backup = None
    if target.exists():
        if not target.is_file(): raise ea.AssetError('Logo destination is not a file.')
        backup = root/'StudioAssetBackups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')/'nba'/target.name
        backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,backup)
    atomic_write(target,built.data)
    with store._lock:
        store._renders.clear();store._archives.clear()
    return target,backup


def higher_priority_override(store,name):
    path = find_case(store.game_dir,'sgsm/'+name)
    return path if path and path.is_file() else None


def _psd_layer(name,rgba,hidden=False):
    h,w = rgba.shape[:2];pixels = w*h
    record = struct.pack('>4iH',0,0,h,w,4)
    for channel in (0,1,2,-1): record += struct.pack('>hI',channel,pixels+2)
    record += b'8BIMnorm'+bytes((255,0,2 if hidden else 0,0))
    n = name.encode('ascii')[:255];pascal = bytes((len(n),))+n;pascal += b'\0'*((-len(pascal))%4)
    extra = struct.pack('>II',0,0)+pascal
    record += struct.pack('>I',len(extra))+extra
    channels = b''.join(b'\0\0'+rgba[:,:,i].tobytes() for i in (0,1,2,3))
    return record,channels


def photoshop_template(spec):
    """PSD v1, transparent artwork layer plus hidden base-reference layer."""
    if spec.game in logo07.LAYOUTS:
        return logo07.template_bytes(spec, dimensions(spec))
    _,entries,t = _base(spec)
    reference = ea.parse_fsh(entries[t.member])[0].rgba
    blank = np.zeros_like(reference)
    layers = [_psd_layer('Your logo - export PNG',blank),_psd_layer('Base reference - hidden',reference,True)]
    layer_info = struct.pack('>h',-len(layers))+b''.join(r for r,c in layers)+b''.join(c for r,c in layers)
    layer_info += b'\0'*(len(layer_info)%2)
    layer_mask = struct.pack('>I',len(layer_info))+layer_info+struct.pack('>I',0)
    header = b'8BPS'+struct.pack('>H',1)+b'\0'*6+struct.pack('>HIIHH',4,t.height,t.width,8,3)
    # Empty color-mode/image-resource sections, followed by layer/mask data.
    return header+struct.pack('>II',0,0)+struct.pack('>I',len(layer_mask))+layer_mask+b'\0\0'+blank.transpose(2,0,1).tobytes()


def export_templates(game,folder):
    folder = Path(folder);folder.mkdir(parents=True,exist_ok=True)
    paths=[];rows=[]
    for spec in logo_types(game):
        w,h = dimensions(spec);name=f'NBA_Live_{game}_{spec.key}_{w}x{h}.psd';path=folder/name
        if path.exists(): raise ea.AssetError(f'{name} already exists; choose a new folder.')
        paths.append((path,photoshop_template(spec)));rows.append(f'| {spec.label} | {w}×{h} | {name} |')
    readme=folder/'LOGO_TEMPLATES_README.md'
    if readme.exists(): raise ea.AssetError('Template instructions already exist; choose a new folder.')
    if game in logo07.LAYOUTS:
        text=logo07.instructions(game,rows)
    else:
        text='# Logo Photoshop templates\n\nDraw/paste on the transparent "Your logo" layer. The hidden base-reference layer shows the original texture arrangement; use it for alignment, then leave it hidden when exporting. Export a single-frame PNG at the exact original dimensions, with transparency. Do not crop, trim, resize or flip. The authoring tool preserves the base APT/EBO placement.\n\nTransition FSH uses a four-character asset code and DXT3 (4-bit alpha); other types use a two-character TEAMABR2-style code.\n\n| Logo type | PNG dimensions (width×height) | Photoshop template |\n|---|---|---|\n'+'\n'.join(rows)+'\n'
    for path,data in paths: atomic_write(path,data)
    atomic_write(readme,text.encode('utf-8'))
    return [p for p,d in paths]+[readme]
