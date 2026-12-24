# SPDX-License-Identifier: GPL-3.0-only
"""EA localization and DBF-driven display names; no game files are modified."""
import json,re,struct
from pathlib import Path
from .assets import find_case
from .ea import AssetError,decompress

TEAM_CODES=['NBA Team','West All-Stars','East All-Stars','Free Agents','Rookies/Sophomores','Retired','Decade All-Stars','Spanish National Team (legacy)','Referee','Rookie Pool','Legends Pool','International All-Stars','European All-Stars','Team adidas','FIBA team']
CONFERENCES=['West','East','East/West All-Stars/International Teams/Rookie & Sophomores','Referee','Decade All-Stars/Retired/Rookie/Free Agents']
DIVISIONS=['Pacific','Northwest','Midwest','Atlantic','Central','Southeast','All-Stars/FIBA teams/Team adidas/Rookies & Sophomores','Free Agents']
COACH_ENUMS={'COLOR':['Pale','White','Brown','Black','Dark Black'],'BODYTYPE':['Normal/Average','Normal/Athletic','Portly'],'EYECOLOR':['Brown','Blue/Grey','Dark Brown','Green'],'EYEWEAR':['None','Glasses']}
WEIGHTS=[5757,7535,408,5274,1092,2565,7332,23,3296,2222]
PREFIXES={'TXT_CZ_':27891,'TXT_CP_SHOE_ACC_GENERIC_':85912,'TXT_CP_SOCK_ACC_RETRO_':81133,'TXT_CP_MULTICOLORED_HEADBAND_':85156,'TXT_CP_NBA_HEADBAND_':70973}
SHOES_05=json.loads(Path(__file__).with_name('shoe_names_05.json').read_text())

def key_hash(prefix,number):return (PREFIXES[prefix]+sum(WEIGHTS[int(n)] for n in str(number) if n.isascii() and n.isdigit()))&0xffffffff


class EaLocalization:
    def __init__(self,data):
        data=decompress(data)
        if len(data)<8:raise AssetError('Localization header is truncated')
        version,count=struct.unpack_from('<II',data)
        if version!=0x10100:raise AssetError(f'Unsupported localization header 0x{version:08X}')
        end=8+count*12
        if not 0<count<=1000000 or end>len(data):raise AssetError('Invalid localization table count')
        self.entries={};strings={}
        def string(at):
            if at in (0,0xffffffff):return ''
            if not end<=at<len(data):raise AssetError('Localization string offset is outside the string pool')
            if at in strings:return strings[at]
            stop=data.find(b'\0',at)
            if stop<0:raise AssetError('Unterminated localization string')
            raw=data[at:stop]
            try:result=raw.decode('utf-8')
            except UnicodeDecodeError:result=raw.decode('latin-1')
            strings[at]=result;return result
        for i in range(count):
            h=struct.unpack_from('<I',data,8+i*4)[0];key=struct.unpack_from('<I',data,8+count*4+i*4)[0];value=struct.unpack_from('<I',data,8+count*8+i*4)[0];self.entries.setdefault(h,[]).append((string(key),string(value)))
    def lookup(self,h,key=None):
        candidates=self.entries.get(h,[])
        if key is not None:
            exact=[value for stored,value in candidates if stored==key]
            if len(exact)==1:return exact[0]
            if len(exact)>1:return ''
        if len(candidates)!=1:return ''
        stored,value=candidates[0]
        return value if key is None or not stored or stored==key else ''


class LocalizationCatalog:
    def __init__(self,root=None):
        self.sources=[];self.tables=[];self.errors=[]
        if root is None:return
        for name in ('locale.eng','gameloc.eng'):
            path=find_case(root,'loc/'+name)
            if path is None:continue
            try:
                with path.open('rb') as stream:data=stream.read(32*1024*1024+1)
                if len(data)>32*1024*1024:raise AssetError('Localization file exceeds 32 MiB')
                self.tables.append(EaLocalization(data));self.sources.append(str(path))
            except (OSError,ValueError) as e:self.errors.append(f'{name}: {e}')
    def lookup(self,prefix,number):
        key=f'{prefix}{number}';h=key_hash(prefix,number)
        for table in self.tables:
            text=table.lookup(h,key)
            if text:return text
        return ''
    def fixed(self,h):
        for table in self.tables:
            text=table.lookup(h)
            if text:return text
        return ''


class LookupNames:
    def __init__(self,roster,catalog):self.roster=roster;self.catalog=catalog;self.ordinals={}
    def ordinal(self,table_name,field,values,identity):
        key=(table_name,field,tuple(values))
        if key not in self.ordinals:
            table=self.roster.tables[table_name];found=set()
            if table_name=='shoesacc.dbf' and table.has('ID') and table.has(field):
                # Identity ordinals survive logical and physical deletion. Sentinel
                # IDs never represent an exported generic shoe artwork/label.
                for row in range(table.count):
                    at=table.header_len+row*table.record_len
                    def numeric(name):
                        f=table.by_name[name]
                        try:return int(bytes(table._data[at+f.offset:at+f.offset+f.length]).strip())
                        except ValueError:return -1
                    row_id=numeric('ID')
                    if row_id>0 and numeric(field) in values:found.add(row_id)
            else:found={table.integer(i,'ID') for i in range(len(table)) if table.integer(i,'ID')>0 and table.value(i,'DELETED')!='True' and table.integer(i,field,-1) in values}
            ids=sorted(found);self.ordinals[key]={n:i+1 for i,n in enumerate(ids)}
        return self.ordinals[key].get(identity)
    def name(self,table_name,row):
        t=self.roster.tables[table_name];identity=t.integer(row,'ID');loc=t.integer(row,'LOCID');kind=t.integer(row,'COLOURTYPE',-1);text=''
        if identity==0:return 'None'
        if identity==-1:return 'Default'
        if table_name=='eyeacc.dbf' and 55<=loc<=86:
            colors=['Black','White','Royal Blue','Navy Blue','Light Green','Dark Green','Light Red','Dark Red','Light Purple','Dark Purple','Teal','Turquoise','Light Yellow','Dark Yellow','Orange','Gray'];return colors[15-(loc-55)%16]+' '+('New School' if loc<=70 else 'Old School')
        if table_name=='shoesacc.dbf':
            ordinal=self.ordinal(table_name,'SHOEBRAND',(4,),identity)
            if ordinal:text=self.catalog.lookup('TXT_CP_SHOE_ACC_GENERIC_',ordinal)
        elif table_name=='sockacc.dbf':
            if kind in (3,4):
                ordinal=self.ordinal(table_name,'COLOURTYPE',(3,4),identity)
                if ordinal:text=self.catalog.lookup('TXT_CP_SOCK_ACC_RETRO_',ordinal)
            elif kind==2:
                ordinal=self.ordinal(table_name,'COLOURTYPE',(2,),identity);maximum=max((t.integer(i,'LOCID') for i in range(len(t)) if t.integer(i,'COLOURTYPE',-1)==1 and t.value(i,'DELETED')!='True'),default=0)
                if ordinal and maximum:text=self.catalog.lookup('TXT_CZ_',maximum+ordinal)
        elif table_name=='headacc.dbf':
            if kind==0:text=self.catalog.fixed(78508)
            elif kind==2:text=self.catalog.fixed(72546)
            elif kind in (3,4):
                ordinal=self.ordinal(table_name,'COLOURTYPE',(3,4),identity)
                if ordinal:text=self.catalog.lookup('TXT_CP_MULTICOLORED_HEADBAND_',ordinal)
            elif kind in (5,6):
                match=re.search(r'(\d+)$',t.value(row,'TEXNAME').strip())
                if match:text=self.catalog.lookup('TXT_CP_NBA_HEADBAND_',int(match[1]))
        if not text:text=self.catalog.lookup('TXT_CZ_',loc) if t.has('LOCID') else ''
        if not text and table_name=='shoesacc.dbf' and self.roster.game=='05':text=next((name for low,high,name in SHOES_05 if low<=identity<=high),'')
        return text or f"Unresolved {table_name.removesuffix('acc.dbf')} [ID {identity}, LOCID {loc}]"+(f" · {t.value(row,'TEXNAME')}" if t.value(row,'TEXNAME') else '')
