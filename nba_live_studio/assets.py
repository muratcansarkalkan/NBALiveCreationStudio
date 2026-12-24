# SPDX-License-Identifier: GPL-3.0-only
"""Override-first asset lookup. Original VIV files are never rewritten."""
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path,PurePosixPath
import hashlib
import os
import shutil
import tempfile
import threading
from . import ea


def safe_relative(name):
    normalized=str(name).replace('\\','/')
    path=PurePosixPath(normalized)
    if not normalized or not path.parts or path.is_absolute() or any(part in ('..','') for part in path.parts) or ':' in normalized:raise ea.AssetError('Unsafe asset filename')
    return Path(*path.parts)


def find_case(root,name):
    current=Path(root)
    for part in safe_relative(name).parts:
        if not current.is_dir():return None
        matches=[p for p in current.iterdir() if p.name.casefold()==part.casefold()]
        if len(matches)>1:raise ea.AssetError(f'Ambiguous filename {part}')
        if not matches:return None
        current=matches[0]
    return current


class Archive:
    def __init__(self,path):
        self.path=Path(path);stat=self.path.stat();self.signature=(stat.st_size,stat.st_mtime_ns)
        with self.path.open('rb') as stream:
            header=stream.read(16);r=ea.Reader(header);end=r.be32(12)
            if not 16<=end<=min(stat.st_size,64*1024*1024):raise ea.AssetError('Invalid archive directory size')
            stream.seek(0);directory=stream.read(end)
        self.entries=ea.archive_directory(directory,stat.st_size)
    def read(self,name):
        matches=[e for e in self.entries if e.name.casefold()==name.casefold()]
        if not matches:matches=[e for e in self.entries if e.name.replace('\\','/').rsplit('/',1)[-1].casefold()==name.casefold()]
        if len(matches)!=1:raise ea.AssetError(f'{name}: '+('not found in archive' if not matches else 'ambiguous archive entry'))
        entry=matches[0]
        if entry.size>ea.LIMIT:raise ea.AssetError('Archive entry exceeds preview limit')
        with self.path.open('rb') as stream:stream.seek(entry.offset);data=stream.read(entry.size)
        if len(data)!=entry.size:raise ea.AssetError('Archive changed or entry was truncated')
        return ea.decompress(data)
    def extract_all(self,folder):
        folder=Path(folder).resolve();destinations=[]
        # Validate every name before creating any output.
        for e in self.entries:
            target=(folder/safe_relative(e.name)).resolve()
            if not target.is_relative_to(folder):raise ea.AssetError('Extraction path escapes destination')
            if target.exists():raise ea.AssetError(f'Extraction would overwrite {target.name}; choose another folder')
            destinations.append((e,target))
        for e,target in destinations:
            target.parent.mkdir(parents=True,exist_ok=True);atomic_write(target,self.read(e.name))
        return [p for e,p in destinations]


def atomic_write(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.studio-asset-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)


@dataclass(frozen=True)
class AssetRef:
    name:str
    origin:str
    path:Path
    entry:str|None=None
    def read(self):
        if self.entry is not None:return Archive(self.path).read(self.entry)
        if self.path.stat().st_size>ea.LIMIT:raise ea.AssetError('Asset exceeds preview limit')
        return ea.decompress(self.path.read_bytes())


class AssetStore:
    def __init__(self,game_dir):
        self.game_dir=Path(game_dir).resolve();self._archives={};self._renders=OrderedDict();self._lock=threading.RLock()
        if not self.game_dir.is_dir():raise ea.AssetError('Game directory does not exist')
    def archive(self,path):
        path=Path(path);stat=path.stat();key=(str(path.resolve()),stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns,stat.st_ino)
        with self._lock:
            if key not in self._archives:
                self._archives={k:v for k,v in self._archives.items() if k[0]!=key[0]};self._archives[key]=Archive(path)
            return self._archives[key]
    def resolve(self,name,viv=None,uniform=False):
        safe_relative(name)
        loose=['sgsm','nba','faces']+(['sgsm/uniforms','nba/uniforms','faces/uniforms'] if uniform else [])
        for directory in loose:
            path=find_case(self.game_dir,f'{directory}/{name}')
            if path is not None and path.is_file():return AssetRef(name,str(path.relative_to(self.game_dir)),path)
        folders=(['sgsm/uniforms','nba/uniforms','faces/uniforms'] if uniform else [])+['sgsm','nba','faces','fe']
        candidates=[f'{folder}/{viv}' for folder in folders] if viv else []
        for candidate in candidates:
            path=find_case(self.game_dir,candidate)
            if path is None:continue
            archive=self.archive(path);matches=[e for e in archive.entries if e.name.casefold()==name.casefold()]
            if not matches:matches=[e for e in archive.entries if e.name.replace('\\','/').rsplit('/',1)[-1].casefold()==name.casefold()]
            if len(matches)==1:return AssetRef(name,f'{path.relative_to(self.game_dir)} → {matches[0].name}',path,matches[0].name)
            if len(matches)>1:raise ea.AssetError(f'Ambiguous entry {name} in {viv}')
        raise ea.AssetError(f'{name} was not found in loose overrides'+(f' or {viv}' if viv else ''))
    def render(self,ref,portrait=False,frame=0,texture=None,number=None):
        # Reading a VIV reuses its directory index rather than loading the whole archive.
        if ref.entry is not None:data=self.archive(ref.path).read(ref.entry)
        else:data=ref.read()
        key=(hashlib.sha256(data).digest(),portrait,frame,texture,number)
        with self._lock:
            if key in self._renders:self._renders.move_to_end(key);return self._renders[key]
        if data.startswith((b'ShpF',b'SHPI')):
            textures=ea.parse_fsh(data);selected=ea.texture_named(textures,texture) if texture else textures[0]
            if selected is None:raise ea.AssetError(f'FSH texture {texture!r} was not found')
            result=ea.Rendered(selected.rgba,f'{selected.name} · {selected.rgba.shape[1]}×{selected.rgba.shape[0]} · FSH texture')
        else:result=ea.render_big(data,portrait,frame,number)
        with self._lock:
            self._renders[key]=result;self._renders.move_to_end(key)
            while len(self._renders)>24 or sum(v.rgba.nbytes for v in self._renders.values())>96*1024*1024:self._renders.popitem(last=False)
        return result
    def destination(self,name,viv=None,uniform=False):
        try:
            active=self.resolve(name,viv,uniform)
            if active.entry is None:return active.path
        except ea.AssetError:pass
        relative=safe_relative(name)
        if len(relative.parts)!=1:raise ea.AssetError('Install expects a single loose asset filename')
        nba=find_case(self.game_dir,'nba') or self.game_dir/'nba'
        return nba/relative
    def install(self,name,data,viv=None,uniform=False):
        # Validate before writing. Unknown image encodings can still be valid
        # game files, so archive validation does not require preview success.
        if name.lower().endswith('.big'):ea.archive_entries(ea.decompress(data))
        elif name.lower().endswith('.fsh'):ea.parse_fsh(ea.decompress(data))
        else:raise ea.AssetError('Only BIG and FSH loose assets can be installed')
        target=self.destination(name,viv,uniform);backup=None
        if not target.resolve().is_relative_to(self.game_dir):raise ea.AssetError('Override destination resolves outside the game directory')
        if target.exists():
            relative=target.relative_to(self.game_dir);backup=self.game_dir/'StudioAssetBackups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')/relative;backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,backup)
        atomic_write(target,data)
        with self._lock:self._renders.clear();self._archives.clear()
        return target,backup
    def create_override(self,ref,viv=None,uniform=False):
        target=self.destination(ref.name,viv,uniform)
        if ref.entry is None and ref.path.resolve()==target.resolve():return target,None
        return self.install(ref.name,ref.read(),viv,uniform)
