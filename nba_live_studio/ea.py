# SPDX-License-Identifier: GPL-3.0-only
"""EA frontend archive / APT / UI EBO / FSH decoding and bounded NumPy rendering.

Player portraits use the authored 128x128 stage. No texture-only portrait fallback.
"""
from dataclasses import dataclass
from pathlib import Path
import math
import re
import struct
import numpy as np

LIMIT=256*1024*1024
APT_SIGNATURES = (b'Apt Data\x1a',) + tuple(
    b'Apt Data:%d\x1a' % version for version in (3, 5, 6, 7, 8)
)


class AssetError(ValueError):pass


class Reader:
    def __init__(self,data):self.data=data
    def check(self,at,size):
        if at<0 or size<0 or at+size>len(self.data):raise AssetError(f'Truncated asset at 0x{at:X}')
    def unpack(self,fmt,at):self.check(at,struct.calcsize(fmt));return struct.unpack_from(fmt,self.data,at)
    def u32(self,at):return self.unpack('<I',at)[0]
    def i32(self,at):return self.unpack('<i',at)[0]
    def u16(self,at):return self.unpack('<H',at)[0]
    def be32(self,at):return self.unpack('>I',at)[0]
    def text(self,at,end=None):
        self.check(at,1);end=len(self.data) if end is None else end
        pos=self.data.find(b'\0',at,end)
        if pos<0:raise AssetError('Unterminated asset string')
        return self.data[at:pos].decode('latin-1'),pos+1


def refpack_offset(data):
    for at in (0,4):
        if at+2<=len(data) and data[at+1]==0xfb and data[at]&0x10:return at
    return None


def decompress(data):
    start=refpack_offset(data)
    if start is None:return data
    r=Reader(data);flags=data[start];at=start+2;size_bytes=4 if flags&0x80 else 3
    r.check(at,size_bytes);expected=int.from_bytes(data[at:at+size_bytes],'big');at+=size_bytes
    if not 0<expected<=LIMIT:raise AssetError('Invalid RefPack output size')
    if flags&1:r.check(at,size_bytes);at+=size_bytes
    out=bytearray()
    while at<len(data) and len(out)<expected:
        code=data[at]
        if code<=0x7f:
            r.check(at,2);b1=data[at+1];literal=code&3;length=((code&0x1c)>>2)+3;distance=((code&0x60)<<3)+b1+1;at+=2
        elif code<=0xbf:
            r.check(at,3);b1,b2=data[at+1:at+3];literal=(b1>>6)&3;length=(code&0x3f)+4;distance=((b1&0x3f)<<8)+b2+1;at+=3
        elif code<=0xdf:
            r.check(at,4);b1,b2,b3=data[at+1:at+4];literal=code&3;length=((code&0x0c)<<6)+b3+5;distance=((code&0x10)<<12)+(b1<<8)+b2+1;at+=4
        else:
            literal=((code&0x1f)<<2)+4 if code<=0xfb else code&3;at+=1;r.check(at,literal);out.extend(data[at:at+literal]);at+=literal
            if code>0xfb:break
            if len(out)>expected:raise AssetError('RefPack literal run exceeds output size')
            continue
        r.check(at,literal);out.extend(data[at:at+literal]);at+=literal
        if distance>len(out) or len(out)+length>expected:raise AssetError('Invalid RefPack back-reference')
        for _ in range(length):out.append(out[-distance])
    if len(out)!=expected:raise AssetError(f'RefPack ended at {len(out)} of {expected} bytes')
    return bytes(out)


@dataclass(frozen=True)
class Entry:
    name:str
    offset:int
    size:int


def archive_directory(header,total_size):
    r=Reader(header)
    if header[:4] not in (b'BIGF',b'BIG4'):raise AssetError('Expected an EA BIGF/BIG4 archive')
    count,end=r.be32(8),r.be32(12)
    if count>100000 or not 16<=end<=len(header) or end>total_size:raise AssetError('Invalid EA archive directory')
    entries=[];at=16;seen=set()
    for _ in range(count):
        r.check(at,8);off,size=r.unpack('>II',at);name,at=r.text(at+8,end)
        if not name or at>end or (size and off<end) or off+size>total_size:raise AssetError(f'Invalid archive entry {name!r}')
        if name.casefold() in seen:raise AssetError(f'Ambiguous duplicate archive entry {name}')
        seen.add(name.casefold());entries.append(Entry(name,off,size))
    return entries


def archive_entries(data):
    r=Reader(data);end=r.be32(12)
    return archive_directory(data[:end],len(data))


def unpack_big(data):return {e.name:decompress(data[e.offset:e.offset+e.size]) for e in archive_entries(data)}


def compose(p,q):
    a,b,c,d,tx,ty=p;aa,bb,cc,dd,x,y=q
    return (a*aa+b*cc,a*bb+b*dd,c*aa+d*cc,c*bb+d*dd,a*x+b*y+tx,c*x+d*y+ty)


def display_list(data,const,frame=0,number=None):
    r=Reader(data);con=Reader(const)
    if not data.startswith(APT_SIGNATURES):raise AssetError('Unsupported APT signature')
    if not const.startswith(b'Apt constant file'):raise AssetError('Unsupported CONST signature')
    root=con.u32(20);count=con.u32(24);con.check(32,count*8)
    for i in range(count):
        kind,raw=con.unpack('<II',32+i*8)
        if kind==1:con.text(raw)
    r.check(root,28);count,table=r.unpack('<II',root+20)
    if count>100000:raise AssetError('Invalid APT character count')
    r.check(table,count*4);records={}
    for cid in range(count):
        off=r.u32(table+cid*4)
        if off:records[cid]=(off,r.u32(off))
    exports={}
    if number is not None:
        number=str(number)
        if not re.fullmatch(r'(?:[0-9]|[0-9]{2})',number):raise AssetError('Jersey number must be 0–99 or 00')
        pos=12;first=root
        while pos+8<=first:
            ptr,cid=r.unpack('<II',pos)
            if ptr<pos+8 or ptr>=root:break
            first=min(first,ptr);name,_=r.text(ptr);exports[name]=cid;pos+=8
    result=[];placements_processed=0;attached=set()
    def walk(owner,parent,path,stack):
        nonlocal placements_processed
        if owner in stack or len(stack)>64:raise AssetError('Cyclic or excessively nested APT sprites')
        if owner==0:off=root
        else:off,kind=records[owner]
        n,frames=r.unpack('<II',off+8)
        if n>100000:raise AssetError('Invalid APT frame count')
        requested=max(0,min(frame,n-1));r.check(frames,n*8);display={}
        for fr in range(requested+1 if n else 0):
            items,item_table=r.unpack('<II',frames+fr*8)
            placements_processed+=items
            if placements_processed>1000000:raise AssetError('APT display list exceeds preview limit')
            r.check(item_table,items*4)
            for i in range(items):
                at=r.u32(item_table+i*4)
                if not at:continue
                kind=r.u32(at)
                if kind==4:display.pop(r.u32(at+8),None)
                elif kind==3:
                    r.check(at,56);depth,cid=r.unpack('<II',at+8);previous=display.get(depth)
                    if cid==0xffffffff:
                        if previous is None:continue
                        cid=previous[0]
                    transform=r.unpack('<6f',at+16)
                    if not all(math.isfinite(v) for v in transform):raise AssetError('Non-finite APT transform')
                    nameptr=r.u32(at+52);name=r.text(nameptr)[0] if nameptr else (previous[2] if previous else '')
                    display[depth]=(cid,transform,name)
        for depth,(cid,transform,name) in sorted(display.items()):
            off,kind=records.get(cid,(0,0));effective=compose(parent,transform);depth_path=path+(depth,)
            slot=name.casefold().removeprefix('digit_')
            if number is not None and slot in ('left','right','middle'):
                digit=(number[0] if slot=='left' else number[-1]) if len(number)==2 and slot!='middle' else number if len(number)==1 and slot=='middle' else None
                if digit is not None:
                    exported=exports.get('digit_'+digit)
                    if exported is None:raise AssetError(f'APT has no exported digit_{digit} symbol')
                    if records.get(exported,(0,0))[1]!=5:raise AssetError('Jersey digit export is not a sprite')
                    walk(exported,effective,depth_path+(100000,),stack+(owner,));attached.add(slot)
                continue
            if kind==1:
                image=r.u32(off+24)
                if records.get(image,(0,0))[1]!=7:image=cid-1 if records.get(cid-1,(0,0))[1]==7 else None
                result.append(dict(mesh=str(cid-1),image=image,external_image=r.u32(records[image][0]+8) if image is not None else None,matrix=effective,depth=depth_path))
            elif kind==5:walk(cid,effective,depth_path,stack+(owner,))
    walk(0,(1,0,0,1,0,0),(),())
    expected={'middle'} if number is not None and len(number)==1 else {'left','right'}
    if number is not None and attached!=expected:raise AssetError('APT jersey number containers were not found for this frame')
    return sorted(result,key=lambda x:x['depth'])


def parse_ebo(data):
    r=Reader(data)
    if data[:4]!=b'EBO\0' or r.u32(4)!=0x11:raise AssetError('Unsupported UI EBO (expected version 0x11)')
    external,meshes,strings=r.unpack('<III',24);external_count,mesh_count=r.unpack('<HH',40)
    if meshes+mesh_count*12!=strings:raise AssetError('Invalid UI EBO mesh table')
    r.check(external,external_count*24);r.check(meshes,mesh_count*12);profiles={}
    for i in range(external_count):
        at=external+i*24;name_off,relative,links=r.unpack('<III',at+12);name,_=r.text(strings+name_off)
        if at+relative+links*4>meshes:raise AssetError('Invalid UI EBO binding links')
        for j in range(links):profiles[at+r.i32(at+relative+j*4)]=name
    assets=[]
    for match in re.finditer(rb'[\x20-\x7e]{4,}\0',data):
        name=match.group()[:-1].decode('ascii')
        if re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$-]*\d+',name) and name not in ('Float3','Matrix4') and name not in assets:assets.append(name)
    batches=[]
    def buffer(at,stride,minimum):
        length,actual,start=r.unpack('<III',at)
        if actual!=stride or length<minimum*stride:raise AssetError('Invalid EBO stream stride or count')
        r.check(start,length);return start
    for i in range(mesh_count):
        at=meshes+i*12;kind,name_off=r.unpack('<II',at);name,_=r.text(strings+name_off)
        if kind!=4 and r.text(strings+kind)[0]!='Geometry':raise AssetError('Unsupported EBO object type')
        mesh=at+8+r.i32(at+8);r.check(mesh,104);n,table=r.unpack('<II',mesh+12)
        if table!=mesh+104 or n>100000:raise AssetError('Invalid EBO batch table')
        r.check(table,n*48)
        for j in range(n):
            row=table+j*48;desc=r.u32(row+12);values=r.unpack('<9I',desc)
            record,pos,col,idx,nv,nt,matrix,unused,material=values
            if record not in (3,5) or not 0<nv<=1000000 or nt>1000000:raise AssetError('Unsupported EBO stream descriptor')
            vp=buffer(pos,12,nv);cp=buffer(col,4,nv);ip=buffer(idx,2,nt+2)
            vertices=np.frombuffer(data,dtype='<f4',count=nv*3,offset=vp).reshape(nv,3).astype(np.float64)
            if not np.isfinite(vertices).all():raise AssetError('Non-finite EBO vertex')
            colors=np.frombuffer(data,dtype=np.uint8,count=nv*4,offset=cp).reshape(nv,4)[:,[2,1,0,3]].copy()
            strip=np.frombuffer(data,dtype='<u2',count=nt+2,offset=ip);triangles=[]
            for k in range(2,len(strip)):
                a,b,c=map(int,strip[k-2:k+1])
                if k%2:a,b=b,a
                if len({a,b,c})<3:continue
                if max(a,b,c)>=nv:raise AssetError('EBO index exceeds vertex count')
                triangles.append((a,b,c))
            batches.append(dict(mesh=name,vertices=vertices,colors=colors,triangles=triangles,matrix_offset=matrix,material=material,profile=profiles.get(row,'unbound'),texture=None))
    materials=sorted({b['material'] for b in batches if 'Texture' in b['profile']})
    if materials and len(materials)==len(assets):
        mapping=dict(zip(materials,assets))
        for b in batches:b['texture']=mapping.get(b['material'])
    return batches


@dataclass
class Texture:
    name:str
    rgba:np.ndarray


def rgb565(v):
    r,g,b=(v>>11)&31,(v>>5)&63,v&31
    return np.stack(((r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2)),axis=-1)


def decode_pixels(payload,width,height,fmt):
    pixels=width*height
    if not 0<width<=8192 or not 0<height<=8192 or pixels*4>LIMIT:raise AssetError('Invalid texture dimensions')
    if fmt in (0x7d,0x7f):
        channels=4 if fmt==0x7d else 3
        if len(payload)<pixels*channels:raise AssetError('Truncated FSH pixels')
        source=np.frombuffer(payload,dtype=np.uint8,count=pixels*channels).reshape(height,width,channels)
        result=np.empty((height,width,4),dtype=np.uint8);result[:,:,:3]=source[:,:,[2,1,0]];result[:,:,3]=source[:,:,3] if channels==4 else 255;return result
    if fmt in (0x7e,0x78,0x6d):
        if len(payload)<pixels*2:raise AssetError('Truncated 16-bit FSH pixels')
        v=np.frombuffer(payload,dtype='<u2',count=pixels).astype(np.uint32).reshape(height,width);result=np.empty((height,width,4),dtype=np.uint8)
        if fmt==0x78:result[:,:,:3]=rgb565(v);result[:,:,3]=255
        elif fmt==0x7e:
            for c,shift in enumerate((10,5,0)):
                value=(v>>shift)&31;result[:,:,c]=(value<<3)|(value>>2)
            result[:,:,3]=np.where(v&0x8000,255,0)
        else:
            for c,shift in enumerate((8,4,0,12)):result[:,:,c]=((v>>shift)&15)*17
        return result
    if fmt not in (0x60,0x61,0x62):raise AssetError(f'Unsupported FSH format 0x{fmt:02X}')
    block_size=8 if fmt==0x60 else 16;required=((width+3)//4)*((height+3)//4)*block_size
    if len(payload)<required:raise AssetError('Truncated DXT texture')
    out=np.zeros((height,width,4),dtype=np.uint8);at=0
    for y in range(0,height,4):
        for x in range(0,width,4):
            start=at+(0 if fmt==0x60 else 8);c0,c1,bits=struct.unpack_from('<HHI',payload,start)
            colors=np.zeros((4,4),dtype=np.uint32);colors[0,:3]=rgb565(np.array(c0,dtype=np.uint32));colors[1,:3]=rgb565(np.array(c1,dtype=np.uint32));colors[:2,3]=255
            if fmt!=0x60 or c0>c1:
                colors[2,:3]=(2*colors[0,:3]+colors[1,:3])//3;colors[3,:3]=(colors[0,:3]+2*colors[1,:3])//3;colors[2:,3]=255
            else:colors[2,:3]=(colors[0,:3]+colors[1,:3])//2;colors[2,3]=255
            block=np.array([colors[(bits>>(2*i))&3] for i in range(16)],dtype=np.uint8).reshape(4,4,4)
            if fmt==0x61:
                alpha=int.from_bytes(payload[at:at+8],'little');block[:,:,3]=np.array([((alpha>>(4*i))&15)*17 for i in range(16)],dtype=np.uint8).reshape(4,4)
            elif fmt==0x62:
                a0,a1=payload[at:at+2];indices=int.from_bytes(payload[at+2:at+8],'little');alpha=[a0,a1]
                if a0>a1:alpha.extend(((7-i)*a0+i*a1)//7 for i in range(1,7))
                else:alpha.extend(((5-i)*a0+i*a1)//5 for i in range(1,5));alpha.extend([0,255])
                block[:,:,3]=np.array([alpha[(indices>>(3*i))&7] for i in range(16)],dtype=np.uint8).reshape(4,4)
            h,w=min(4,height-y),min(4,width-x);out[y:y+h,x:x+w]=block[:h,:w];at+=block_size
    return out


def parse_shpi(data):
    """Classic PC FSH: little-endian SHPI directory and 16-byte image headers.

    Layout reference: AndyGura/tailslab resources/NFS4.md (format facts only).
    """
    r=Reader(data)
    if r.u32(4)!=len(data):raise AssetError('Invalid SHPI declared size')
    count=r.u32(8)
    if count>100000:raise AssetError('Invalid SHPI item count')
    r.check(16,count*8);entries=[]
    for i in range(count):
        raw,offset=r.unpack('<4sI',16+i*8)
        if offset<16+count*8:raise AssetError('Invalid SHPI item offset')
        r.check(offset,16);entries.append((raw.split(b'\0',1)[0].decode('latin-1'),offset))
    out=[];unsupported=[];offsets=sorted({at for name,at in entries}|{len(data)})
    for name,at in entries:
        code=data[at];fmt=code&0x7f
        if fmt not in (0x60,0x61,0x62,0x6d,0x78,0x7d,0x7e,0x7f):
            unsupported.append(f'{name}: 0x{code:02X}');continue
        width,height=r.unpack('<HH',at+4);end=next(v for v in offsets if v>at);payload=data[at+16:end]
        if code&0x80:
            if refpack_offset(payload) is None:raise AssetError(f'Unsupported compressed SHPI image {name}')
            payload=decompress(payload)
        out.append(Texture(name,decode_pixels(payload,width,height,fmt)))
    if not out:raise AssetError('No supported SHPI texture found'+(': '+', '.join(unsupported) if unsupported else ''))
    return out


def parse_fsh(data):
    if data.startswith(b'SHPI'):return parse_shpi(data)
    r=Reader(data)
    if data[:4]!=b'ShpF' or r.u32(4)!=len(data):raise AssetError('Invalid ShpF header or declared size')
    count=r.be32(8)
    if count>100000:raise AssetError('Invalid FSH texture count')
    at=16;out=[]
    for _ in range(count):
        offset,size=r.unpack('>II',at);name,at=r.text(at+8);r.check(offset,size);r.check(offset,32)
        if size<32:raise AssetError('Invalid FSH image header')
        raw,flags=r.unpack('<HH',offset);header=r.u32(offset+8);width,height=r.unpack('<II',offset+24)
        if not 32<=header<=size or flags & ~0x2000:raise AssetError(f'Unsupported FSH image header for {name}')
        pixels=r.u32(offset+12);end=offset+size if not pixels or header+pixels>size else offset+header+pixels
        out.append(Texture(name,decode_pixels(data[offset+header:end],width,height,raw&0x7f)))
    if not out:raise AssetError('FSH has no textures')
    return out


def texture_named(textures,name):
    exact=[t for t in textures if t.name.casefold()==name.casefold()]
    if exact:return exact[0]
    matches=[t for t in textures if t.name.rsplit(':',1)[-1].casefold()==name.casefold()]
    return matches[0] if len(matches)==1 else None


def resolve_texture(textures,batch,image,external_image=None):
    name=batch['texture']
    if name:
        exact=texture_named(textures,name)
        if exact:return exact
        matches=[t for t in textures if name.casefold().endswith(t.name.casefold())]
        if matches:return max(matches,key=lambda t:len(t.name))
    for candidate in (external_image,image):
        if candidate is not None:
            texture=texture_named(textures,str(candidate))
            if texture is not None:return texture
    return None


def over(destination,source):
    """Straight-alpha source-over, with integer rounding and no premultiplied halos."""
    s=source.astype(np.uint32);d=destination.astype(np.uint32);sa=s[:,:,3:4];da=d[:,:,3:4];inv=255-sa;alpha=sa+(da*inv+127)//255
    prem=s[:,:,:3]*sa+(d[:,:,:3]*da*inv+127)//255
    rgb=(prem+alpha//2)//np.maximum(alpha,1)
    result=np.concatenate((np.minimum(rgb,255),alpha),axis=2).astype(np.uint8)
    destination[:]=np.where(sa>0,result,destination)


def rasterize(vertices,triangles,colors,texture,uv,width,height):
    layer=np.zeros((height,width,4),dtype=np.uint8)
    # A UI batch is one surface. Assign shared-edge pixels once so translucent
    # quads do not develop a double-blended diagonal seam.
    covered=np.zeros((height,width),dtype=bool)
    for indices in triangles:
        a,b,c=vertices[list(indices)];left=max(0,math.floor(min(a[0],b[0],c[0])));right=min(width,math.ceil(max(a[0],b[0],c[0])));top=max(0,math.floor(min(a[1],b[1],c[1])));bottom=min(height,math.ceil(max(a[1],b[1],c[1])))
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if left>=right or top>=bottom or abs(den)<1e-9:continue
        xx,yy=np.meshgrid(np.arange(left,right)+.5,np.arange(top,bottom)+.5)
        wa=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        wb=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;wc=1-wa-wb
        inside=(wa>=-.00001)&(wb>=-.00001)&(wc>=-.00001)&~covered[top:bottom,left:right]
        if texture is not None:
            coords=wa[:,:,None]*uv[indices[0]]+wb[:,:,None]*uv[indices[1]]+wc[:,:,None]*uv[indices[2]]
            h,w=texture.rgba.shape[:2];coords=np.clip(coords,0,1);tx=np.minimum(w-1,(coords[:,:,0]*w).astype(int));ty=np.minimum(h-1,(coords[:,:,1]*h).astype(int));pixels=texture.rgba[ty,tx]
        else:
            pixels=np.floor(wa[:,:,None]*colors[indices[0]]+wb[:,:,None]*colors[indices[1]]+wc[:,:,None]*colors[indices[2]]+.5).clip(0,255).astype(np.uint8)
        layer[top:bottom,left:right][inside]=pixels[inside];covered[top:bottom,left:right]|=inside
    return layer


@dataclass
class Rendered:
    rgba:np.ndarray
    detail:str


def render_big(data,portrait=False,frame=0,number=None):
    entries=unpack_big(data)
    def stem(name):return name.replace('\\','/').rsplit('/',1)[-1].rsplit('.',1)[0].casefold()
    pairs=[]
    for name,payload in entries.items():
        if name.lower().endswith('.apt'):
            companions={ext:next((v for k,v in entries.items() if k.lower().endswith(ext) and stem(k)==stem(name)),None) for ext in ('.const','.ebo','.fsh')}
            if companions['.const'] is not None and companions['.ebo'] is not None:pairs.append((name,payload,companions))
    if not pairs:raise AssetError('BIG has no matching APT/CONST/EBO scene')
    name,apt,companions=pairs[0];items=display_list(apt,companions['.const'],frame,number);batches=parse_ebo(companions['.ebo']);textures=parse_fsh(companions['.fsh']) if companions['.fsh'] is not None else [];width,height=(128,128) if portrait else (640,480);stage=np.zeros((height,width,4),dtype=np.uint8);r=Reader(companions['.ebo']);rendered=0
    for item in items:
        for batch in batches:
            if batch['mesh']!=item['mesh']:continue
            vertices=batch['vertices'];a,b,c,d,x,y=item['matrix'];screen=np.column_stack((a*vertices[:,0]+b*vertices[:,1]+x,c*vertices[:,0]+d*vertices[:,1]+y))
            if not np.isfinite(screen).all():raise AssetError('Invalid composed geometry')
            texture=resolve_texture(textures,batch,item['image'],item.get('external_image'));uv=None
            if texture is None and (item['image'] is not None or 'Texture' in batch['profile'] or batch['texture']):raise AssetError(f'Cannot resolve texture for mesh {batch["mesh"]}; FSH names: {", ".join(t.name for t in textures)}')
            if texture is not None:
                matrix=np.array(r.unpack('<16f',batch['matrix_offset'])).reshape(4,4)
                if not np.isfinite(matrix).all():raise AssetError('Invalid EBO UV matrix')
                xyz=np.column_stack((vertices,np.ones(len(vertices))));uv=(xyz@matrix[:2,:].T)/np.array([texture.rgba.shape[1],texture.rgba.shape[0]])
            layer=rasterize(screen,batch['triangles'],batch['colors'],texture,uv,width,height);over(stage,layer);rendered+=1
    visible=np.argwhere(stage[:,:,3]>0)
    if not len(visible):raise AssetError(f'No visible pixels on the {width}×{height} canvas at frame {frame}; placement was not adjusted')
    if not portrait:
        top,left=visible.min(axis=0);bottom,right=visible.max(axis=0)+1;stage=stage[top:bottom,left:right].copy()
    return Rendered(stage,f'{name} · {stage.shape[1]}×{stage.shape[0]} · frame {frame} · {rendered} batches'+(' · fixed canvas' if portrait else ' · thumbnail')+(f' · #{number}' if number is not None else ''))
