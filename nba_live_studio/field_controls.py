# SPDX-License-Identifier: GPL-3.0-only
import re
from PyQt6 import QtCore,QtGui,QtWidgets as W

RGB_FIELDS=set('HEADWCOL HEADWCOL2 HEADWCOL3 SOCKCOLOR SOCKCOL2 SOCKCOL3 LFINGCOL RFINGCOL LWRISTCOL LWRISTCOL2 RWRISTCOL RWRISTCOL2 LARMCOL RARMCOL LELBOWCOL RELBOWCOL LBICEPCOL RBICEPCOL COMPCOL LKNEECOL LKNEECOL2 RKNEECOL RKNEECOL2 LLOWLEGCOL LLOWLEGCO2 RLOWLEGCOL RLOWLEGCO2 AUTOCOLOR AUTOCOLOR2 AUTOCOLOR3'.split())

def is_rgb(table,field):
    f=table.by_name.get(field.upper())
    return f is not None and f.type in ('N','F') and (field.upper() in RGB_FIELDS or field.upper().endswith('RGB') and f.length>=6)


ENUMS={
 'COLOR':['Pale White','White','Brown / Light Black','Black','Dark Black'],
 'MUSCLETEXT':['Not muscular','Muscular','Cut'],
 'HAIRTYPE':['None (Regular hairstyle)','Long Hair','Braids'],
 'LBICEPBAND':['None','Team Band','Band (specify color)','Team Sleeve','Sleeve (specify color)'],
 'LELBOWBAND':['None','Team Band','Band (specify color)','Team Pad','Pad (specify color)'],
 'LFARMBAND':['None','Team Band','Band (specify color)'],
 'LWRISTBAND':['None','Team Wristband','Wristband (specify color)','Team Rubberband','Rubberband (specify color)','Team Long Wristband','Long Wristband (specify color)','Double Rubberbands (specify 2 colors)','Team Double Rubberbands'],
 'LFINGER':['None','Team Strap','Strap (specify color)'],
 'COMPSHORT':['None','Team Shorts','Shorts (specify color)'],
 'LKNEEPAD':['None','Team Pad','Pad (specify color)','Team Sleeve','Sleeve (specify color)','Team Strap','Strap (specify color)','Two-Colored Pad (specify 2 colors)','Team Two Colored Pad'],
 'LLOWLEG':['None','Team Band','Band (specify color)','Team Short Sleeve','Short Sleeve (specify color)','Team Long Sleeve','Long Sleeve (specify color)','Multicolored Sleeve (specify 2 colors)','Team Multicolored Sleeve'],
 'LOGO':['False','True'],
}
for left,right in [('LBICEPBAND','RBICEPBAND'),('LELBOWBAND','RELBOWBAND'),('LFARMBAND','RFARMBAND'),('LWRISTBAND','RWRISTBAND'),('LFINGER','RFINGER'),('LKNEEPAD','RKNEEPAD'),('LLOWLEG','RLOWLEG')]:ENUMS[right]=ENUMS[left]


def accessory_bindings():
    result=[]
    for side in ('L','R'):
        for part,col in [('BICEPBAND','BICEPCOL'),('ELBOWBAND','ELBOWCOL')]:result.append((side+part,[side+col],lambda v:1 if v in (2,4) else 0))
        for part,col in [('FARMBAND','ARMCOL'),('FINGER','FINGCOL')]:result.append((side+part,[side+col],lambda v:1 if v==2 else 0))
        for part,cols in [('WRISTBAND',[side+'WRISTCOL',side+'WRISTCOL2']),('KNEEPAD',[side+'KNEECOL',side+'KNEECOL2']),('LOWLEG',[side+'LOWLEGCOL',side+'LOWLEGCO2'])]:result.append((side+part,cols,lambda v:2 if v==7 else 1 if v in (2,4,6) else 0))
    result.append(('COMPSHORT',['COMPCOL'],lambda v:1 if v==2 else 0));return result


def birth_towns(roster):
    towns=roster.tables.get('birthtown.dbf');states=roster.tables.get('birthstate.dbf');names={}
    if states is not None:names={states.integer(i,'ID'):states.value(i,'BIRTHSTATE') for i in range(len(states)) if states.value(i,'DELETED')!='True'}
    if towns is None:return []
    return sorted([((', '.join(v for v in (towns.value(i,'BIRTHTOWN'),names.get(towns.integer(i,'BSTATEID'),'')) if v) or 'Unknown town')+f" [{towns.integer(i,'ID')}]",towns.integer(i,'ID')) for i in range(len(towns)) if towns.value(i,'DELETED')!='True'],key=lambda x:x[0].casefold())


class HeightCombo(W.QComboBox):
    def __init__(self,parent=None):
        super().__init__(parent);self.setEditable(True);self.setInsertPolicy(W.QComboBox.InsertPolicy.NoInsert)
        for n in range(60,97):self.addItem(f"{n//12}'{n%12}\"",n)
    def setValue(self,n):
        i=self.findData(n)
        if i<0:self.insertItem(0,f'Raw height: {n}',n);i=0
        self.setCurrentIndex(i)
    def value(self):
        if self.currentIndex()>=0 and self.currentText()==self.itemText(self.currentIndex()):return self.currentData()
        match=re.fullmatch(r'''\s*(\d+)\s*'\s*(\d{1,2})\s*"?\s*''',self.currentText())
        if match:
            feet,inches=map(int,match.groups());n=feet*12+inches
            if inches<12 and 60<=n<=96:return n
        raise ValueError('Choose a height from 5\'0" to 8\'0", such as 6\'3".')


class ColorEditor(W.QWidget):
    def __init__(self,table,row,field,commit,error,parent=None):
        super().__init__(parent);self.table=table;self.row=row;self.field=field;self.commit=commit;self.error=error
        layout=W.QHBoxLayout(self);layout.setContentsMargins(0,0,0,0);self.swatch=W.QLabel();self.swatch.setFixedSize(28,24);self.edit=W.QLineEdit();self.edit.setObjectName(field+'_hex');self.pick=W.QPushButton('Pick…');layout.addWidget(self.swatch);layout.addWidget(self.edit,1);layout.addWidget(self.pick);self.sync();self.edit.editingFinished.connect(self.finish);self.edit.studio_finish=self.finish;self.pick.clicked.connect(self.choose)
    def sync(self):
        text=self.table.value(self.row,self.field)
        try:
            n=int(text)
            if not 0<=n<=0xffffff:raise ValueError()
            shown=f'#{n:06X}'
        except ValueError:shown=text
        self.edit.setText(shown);self.swatch.setStyleSheet(f'background:{shown if QtGui.QColor(shown).isValid() else "transparent"};border:1px solid #888;');self.setToolTip(f'{self.field}: {text} (decimal RGB)')
    def finish(self):
        text=self.edit.text().strip()
        if text==self.table.value(self.row,self.field):return True
        if not re.fullmatch(r'#[0-9a-fA-F]{6}',text):self.error('Enter a color as #RRGGBB.');self.sync();return False
        n=int(text[1:],16)
        if self.table.value(self.row,self.field)!=str(n) and not self.commit(n):self.sync();return False
        self.sync();return True
    def choose(self):
        color=QtGui.QColor.fromRgb(self.table.integer(self.row,self.field)&0xffffff);chosen=W.QColorDialog.getColor(color,self,'Choose '+self.field)
        if chosen.isValid():self.edit.setText(chosen.name().upper());self.finish()


class ColorDelegate(W.QStyledItemDelegate):
    def createEditor(self,parent,option,index):
        model=index.model();source=model.mapToSource(index) if hasattr(model,'mapToSource') else index;table_model=source.model();field=table_model.columns[source.column()]
        if is_rgb(table_model.table,field):
            color=QtGui.QColor.fromRgb(table_model.table.integer(source.row(),field)&0xffffff);chosen=W.QColorDialog.getColor(color,parent,'Choose '+field)
            if chosen.isValid():model.setData(index,chosen.rgb()&0xffffff)
            return None
        return super().createEditor(parent,option,index)
