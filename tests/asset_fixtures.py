# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic, redistributable frontend geometry; no original game assets."""
import struct
import numpy as np


def big(entries):
    header_end=16+sum(8+len(name.encode('latin-1'))+1 for name in entries);directory=bytearray();payload=bytearray();offset=header_end
    for name,data in entries.items():directory.extend(struct.pack('>II',offset,len(data))+name.encode('latin-1')+b'\0');payload.extend(data);offset+=len(data)
    return struct.pack('>4sIII',b'BIGF',offset,len(entries),header_end)+directory+payload


def compressed_literals(data):
    stream=bytearray(b'\x10\xfb'+len(data).to_bytes(3,'big'));at=0
    while len(data)-at>=4:
        count=min(112,(len(data)-at)//4*4);stream.append(0xe0+(count-4)//4);stream.extend(data[at:at+count]);at+=count
    stream.append(0xfc+len(data)-at);stream.extend(data[at:]);return bytes(stream)


def fsh(name='1',rgba=None,fmt=0x017d,payload=None,width=2,height=2):
    if rgba is None:rgba=np.full((height,width,4),(240,90,30,128),dtype=np.uint8)
    height,width=rgba.shape[:2]
    if payload is None:payload=rgba[:,:,[2,1,0,3]].tobytes()
    offset=16+8+len(name)+1;size=32+len(payload);data=bytearray(offset+size);data[:4]=b'ShpF';struct.pack_into('<I',data,4,len(data));struct.pack_into('>I',data,8,1);struct.pack_into('>II',data,16,offset,size);data[24:24+len(name)+1]=name.encode()+b'\0';struct.pack_into('<HH',data,offset,fmt,0);struct.pack_into('<II',data,offset+8,32,len(payload));struct.pack_into('<II',data,offset+24,width,height);data[offset+32:]=payload;return bytes(data)


def apt(nested=False,offscreen=False,remove_frame=False,cycle=False):
    data=bytearray(768);data[:11]=b'Apt Data:7\x1a';root=64
    struct.pack_into('<II',data,root+8,2 if remove_frame else 1,208);struct.pack_into('<II',data,root+20,4 if nested else 3,96)
    struct.pack_into('<III',data,96,0,128,160);struct.pack_into('<I',data,128,7);struct.pack_into('<I',data,160,1);struct.pack_into('<I',data,184,1)
    if nested:struct.pack_into('<I',data,108,192);struct.pack_into('<I',data,192,5);struct.pack_into('<II',data,200,1,512)
    struct.pack_into('<II',data,208,1,224);struct.pack_into('<I',data,224,256)
    def placement(at,cid,matrix):
        struct.pack_into('<I',data,at,3);struct.pack_into('<II',data,at+8,1,cid);struct.pack_into('<6f',data,at+16,*matrix)
    matrix=(2,0,0,2,5,7) if nested else (1,0,0,1,200 if offscreen else 20,30)
    placement(256,3 if nested else 2,matrix)
    if nested:struct.pack_into('<II',data,512,1,528);struct.pack_into('<I',data,528,544);placement(544,3 if cycle else 2,(1,0,0,1,10,12))
    if remove_frame:struct.pack_into('<II',data,216,1,232);struct.pack_into('<I',data,232,640);struct.pack_into('<I',data,640,4);struct.pack_into('<I',data,648,1)
    con=bytearray(32);con[:17]=b'Apt constant file';struct.pack_into('<II',con,20,root,0)
    return bytes(data),bytes(con)


def ebo():
    data=bytearray(440);data[:4]=b'EBO\0';struct.pack_into('<I',data,4,17);struct.pack_into('<III',data,24,48,48,60);struct.pack_into('<HH',data,40,0,1)
    struct.pack_into('<IIi',data,48,4,0,24);data[60:62]=b'1\0';struct.pack_into('<II',data,92,1,184);struct.pack_into('<I',data,196,232)
    struct.pack_into('<9I',data,232,3,268,280,292,4,2,376,0,0)
    struct.pack_into('<III',data,268,48,12,304);struct.pack_into('<III',data,280,16,4,352);struct.pack_into('<III',data,292,8,2,368)
    struct.pack_into('<12f',data,304,0,0,0,32,0,0,0,32,0,32,32,0);data[352:368]=bytes([255])*16;struct.pack_into('<4H',data,368,0,1,2,3)
    matrix=[0.0]*16;matrix[0]=matrix[5]=2/32;matrix[10]=matrix[15]=1;struct.pack_into('<16f',data,376,*matrix)
    return bytes(data)


def scene(**kwargs):
    movie,constants=apt(**kwargs)
    return big({'portrait.apt':movie,'portrait.const':constants,'portrait.ebo':ebo(),'portrait.fsh':fsh()})


def numbered_scene():
    """Synthetic exported glyph sprites with authored number containers."""
    data=bytearray(4096);data[:11]=b'Apt Data:7\x1a';root=256
    for i,digit in enumerate('0723'):
        ptr=64+i*12;name=f'digit_{digit}'.encode()+b'\0';data[ptr:ptr+len(name)]=name;struct.pack_into('<II',data,12+i*8,ptr,3+i)
    struct.pack_into('<II',data,root+8,1,800);struct.pack_into('<II',data,root+20,10,320)
    struct.pack_into('<II',data,324,400,432);struct.pack_into('<I',data,400,7);struct.pack_into('<I',data,432,1);struct.pack_into('<I',data,456,1)
    for cid in range(3,10):
        off=480+(cid-3)*32;struct.pack_into('<I',data,320+cid*4,off);struct.pack_into('<I',data,off,5)
        if cid<=6:
            frame=832+(cid-3)*16;table=1000+(cid-3)*8;place=1400+(cid-3)*64
            struct.pack_into('<II',data,off+8,1,frame);struct.pack_into('<II',data,frame,1,table);struct.pack_into('<I',data,table,place)
            struct.pack_into('<I',data,place,3);struct.pack_into('<II',data,place+8,1,2);struct.pack_into('<6f',data,place+16,1,0,0,1,int('0723'[cid-3]),0)
    struct.pack_into('<II',data,800,3,1100)
    for i,(name,x) in enumerate([('left',94),('right',128),('middle',111)]):
        place=1800+i*64;ptr=2100+i*16;data[ptr:ptr+len(name)+1]=name.encode()+b'\0';struct.pack_into('<I',data,1100+i*4,place);struct.pack_into('<I',data,place,3);struct.pack_into('<II',data,place+8,i+1,7+i);struct.pack_into('<6f',data,place+16,1,0,0,1,x,124);struct.pack_into('<I',data,place+52,ptr)
    const=bytearray(32);const[:17]=b'Apt constant file';struct.pack_into('<I',const,20,root)
    return bytes(data),bytes(const),big({'jersey.apt':bytes(data),'jersey.const':bytes(const),'jersey.ebo':ebo(),'jersey.fsh':fsh()})
