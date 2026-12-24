# SPDX-License-Identifier: GPL-3.0-only
import struct
from pathlib import Path
from nba_live_studio.dbf import DbfTable
from nba_live_studio.ui import FIELDS


def make_dbf(fields, rows=(), deleted=()):
    header=bytearray(32+len(fields)*32+1);header[0]=3
    width=1+sum(f[2] for f in fields)
    struct.pack_into('<IHH',header,4,0,len(header),width)
    for i,(name,kind,length,*rest) in enumerate(fields):
        pos=32+i*32;encoded=name.encode('ascii');header[pos:pos+len(encoded)]=encoded
        header[pos+11]=ord(kind);header[pos+16]=length;header[pos+17]=rest[0] if rest else 0
    header[-1]=13
    table=DbfTable(bytes(header)+b'\x1a')
    for row in rows:table.append(row)
    data=bytearray(table.bytes())
    for i in deleted:data[len(header)+width*i]=42
    return bytes(data)


def roster_fixture(folder, empty=False):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    names={name for group in FIELDS.values() for label,name in group}|{'CASH_YEAR','CASH_TOTAL','CASH_RAISE','CASH_TEAM','YEARS_LONG','YEARS_LEFT','PREF_LEN','MIN_TARGET','LOWBALLED','ISMINIMUM','PLAYERID','SUPERSTAR','VALIDSSTAR','SGAMES','CSGAMES','CPGAMES','UNKN_NUM','UNKN_TEXT'}
    logical={'DELETED','ISPLAYABLE','ISCREATED','ISGENERATE','ISHISTORIC','ISORIGSS','ISMINIMUM','FACEPATCH'}
    characters={'FNAME','NAME','PLAYERPKG','ID7','UNKN_TEXT'}
    fields=[(name,'C' if name in characters else 'L' if name in logical else 'N',20 if name in characters else 1 if name in logical else 10) for name in sorted(names)]
    player=dict(PLAYERID=1,FNAME='Template',NAME='Player',TEAM=0,ORIGTEAM=0,POSITION=4,NUMBER=9,HEIGHT=84,WEIGHT=250,BIRTHDATE=19800101,FGPBASE=99,CSGAMES=42,CASH_TOTAL=20000,YEARS_LEFT=4,UNKN_NUM=73,UNKN_TEXT='do not inherit',OVERALLRTG=91,CASH_YEAR=1200,PREF_LEN=3)
    (folder/'players.dbf').write_bytes(make_dbf(fields,[] if empty else [player]))
    appearance=[('APPEARID','N',10),('HEIGHT','N',4),('WEIGHT','N',4),('FACEID','N',4),('COLOR','N',2),('AGE','N',3),('ID7','C',7),('EYEWEAR','N',3),('UNKN_TEXT','C',20)]
    (folder/'appearance.dbf').write_bytes(make_dbf(appearance,[] if empty else [dict(APPEARID=1,HEIGHT=84,WEIGHT=250,FACEID=-1,COLOR=4,UNKN_TEXT='template face')]))
    (folder/'teams.dbf').write_bytes(make_dbf([('TEAMNUM','N',4),('CITYNAME','C',20),('TEAMNAME','C',20),('TEAMCODE','N',3)],[dict(TEAMNUM=0,CITYNAME='Boston',TEAMNAME='Celtics',TEAMCODE=0),dict(TEAMNUM=50,CITYNAME='',TEAMNAME='Free Agents',TEAMCODE=3)]))
    (folder/'eyeacc.dbf').write_bytes(make_dbf([('ID','N',3),('LOCID','N',3),('TEXNAME','C',8)],[dict(ID=1,LOCID=55,TEXNAME='go16'),dict(ID=16,LOCID=70,TEXNAME='go01'),dict(ID=17,LOCID=71,TEXNAME='go32'),dict(ID=32,LOCID=86,TEXNAME='go17')]))
    (folder/'notes.txt').write_text('companion file retained\n')
    return folder
