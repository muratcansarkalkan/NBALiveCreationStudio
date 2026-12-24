# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import json
from uuid import uuid4
from PyQt6 import QtCore,QtGui,QtWidgets as W
from .asset_widgets import PreviewWidget

POSITIONS=['C','PF','SF','SG','PG']
def slot_label(slot):
    return POSITIONS[slot] if 0<=slot<5 else f'Bench {slot-4}' if 5<=slot<=11 else f'IR {slot-11}' if 12<=slot<=14 else f'Invalid ({slot})'


MIME='application/x-nbalive-player'

class PlayerTable(W.QTableWidget):
    def __init__(self,manager,kind,headers):
        super().__init__(0,len(headers));self.manager=manager;self.kind=kind;self.setHorizontalHeaderLabels(headers);self.setDragEnabled(True);self.setAcceptDrops(kind=='team');self.setDropIndicatorShown(True);self.setDragDropMode(W.QAbstractItemView.DragDropMode.DragDrop)
    def startDrag(self,actions):
        rows=self.manager.rows if self.kind=='team' else self.manager.pool_rows;index=self.currentRow()
        if 0<=index<len(rows):self.manager.start_drag(self,rows[index])
    def dragEnterEvent(self,event):
        if self.kind=='team' and self.manager.can_drop(event.mimeData()):event.acceptProposedAction()
        else:event.ignore()
    def dragMoveEvent(self,event):self.dragEnterEvent(event)
    def dropEvent(self,event):
        index=self.indexAt(event.position().toPoint());slot=None
        if index.isValid() and index.row()<len(self.manager.rows):slot=self.manager.main.roster.tables['players.dbf'].integer(self.manager.rows[index.row()],'ROSTERPOS')
        if self.manager.drop_player(event.mimeData(),slot):event.setDropAction(QtCore.Qt.DropAction.MoveAction);event.accept()
        else:event.ignore()

class PlayerCard(W.QWidget):
    def __init__(self,court,slot,row):
        super().__init__(court);self.manager=court.manager;self.slot=slot;self.row=row;self.press=None;self.dragged=False;self.highlight=False;self.setAcceptDrops(True)
    def dragEnterEvent(self,event):
        if self.manager.can_drop(event.mimeData()):self.highlight=True;self.update();event.acceptProposedAction()
        else:event.ignore()
    def dragMoveEvent(self,event):self.dragEnterEvent(event)
    def dragLeaveEvent(self,event):self.highlight=False;self.update();event.accept()
    def paintEvent(self,event):
        if self.highlight:
            painter=QtGui.QPainter(self);painter.setPen(QtGui.QPen(QtGui.QColor('#4caee8'),3));painter.drawRect(self.rect().adjusted(2,2,-2,-2));painter.end()
    def dropEvent(self,event):
        self.highlight=False;self.update()
        if self.manager.drop_player(event.mimeData(),self.slot):event.setDropAction(QtCore.Qt.DropAction.MoveAction);event.accept()
        else:event.ignore()
    def mousePressEvent(self,event):
        if event.button()==QtCore.Qt.MouseButton.LeftButton:self.press=event.position().toPoint()
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self.row is not None and self.press is not None and event.buttons()&QtCore.Qt.MouseButton.LeftButton and (event.position().toPoint()-self.press).manhattanLength()>=W.QApplication.startDragDistance():self.press=None;self.manager.start_drag(self,self.row)
        else:super().mouseMoveEvent(event)
    def eventFilter(self,watched,event):
        if event.type()==QtCore.QEvent.Type.MouseButtonPress:self.press=event.position().toPoint();self.dragged=False
        elif event.type()==QtCore.QEvent.Type.MouseMove and self.row is not None and self.press is not None and event.buttons()&QtCore.Qt.MouseButton.LeftButton and (event.position().toPoint()-self.press).manhattanLength()>=W.QApplication.startDragDistance():
            self.press=None;self.dragged=True;watched.setDown(False);self.manager.start_drag(self,self.row);return True
        elif event.type()==QtCore.QEvent.Type.MouseButtonRelease and self.dragged:self.dragged=False;return True
        return super().eventFilter(watched,event)


class Court(W.QWidget):
    def __init__(self,manager):
        super().__init__();self.manager=manager;self.setMinimumSize(850,400);self.background=QtGui.QPixmap(str(Path(__file__).with_name('data')/'court.png'));self.cards=[]
    def update_players(self,rows):
        for card in self.cards:card.hide();card.deleteLater()
        self.cards=[];main=self.manager.main;players=main.roster.tables['players.dbf']
        for slot in range(5):
            matches=[r for r in rows if players.integer(r,'ROSTERPOS')==slot];row=matches[0] if len(matches)==1 else None
            card=PlayerCard(self,slot,row);card.setFixedSize(156,178);layout=W.QVBoxLayout(card);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
            if row is not None:
                preview=PreviewWidget('',lambda r=row:main.portrait_spec(r),main.asset_store,main.choose_game_dir,card,compact=True)
                preview.detail.hide();preview.frame.hide();preview.surface.checkerboard=False
                for button in preview.findChildren(W.QToolButton):button.hide()
                preview.setStyleSheet('QGroupBox{border:0;margin:0;padding:0;}');preview.layout().setContentsMargins(0,0,0,0);preview.setFixedHeight(134);preview.hide();preview.updated.connect(self.update);layout.addSpacing(134)
                text=f"{players.value(row,'FNAME')} {players.value(row,'NAME')}\n#{players.value(row,'NUMBER')} · {players.value(row,'OVERALLRTG')} OVR"
            else:
                empty=W.QLabel('Empty' if not matches else 'Duplicate slot');empty.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);empty.setFixedHeight(134);empty.setStyleSheet('color:#ddd;');layout.addWidget(empty);text='Choose a player below'
            button=W.QPushButton(f'{POSITIONS[slot]} · {text}');button.installEventFilter(card);button.setToolTip('Click to assign the selected player, or drag a player here. Occupied slots swap.');button.clicked.connect(lambda checked=False,s=slot:self.manager.assign(s));layout.addWidget(button)
            self.cards.append(card);card.show()
        self.place_cards();self.update()
    def geometry_for_court(self):
        scale=min(self.width()/472,self.height()/267);return scale,(self.width()-472*scale)/2,(self.height()-267*scale)/2
    def place_cards(self):
        scale,x,y=self.geometry_for_court()
        # Label anchors follow the supplied UI: guards high, wings wide, center low.
        anchors=[(236,222),(410,213),(62,213),(291,82),(181,82)]
        for card,(ax,ay) in zip(self.cards,anchors):card.move(round(x+ax*scale-card.width()/2),max(0,round(y+ay*scale-145)))
    def resizeEvent(self,event):self.place_cards()
    def paintEvent(self,event):
        p=QtGui.QPainter(self);p.fillRect(self.rect(),QtGui.QColor('#16191c'));scale,x,y=self.geometry_for_court();p.drawPixmap(QtCore.QRectF(x,y,472*scale,267*scale),self.background,QtCore.QRectF(self.background.rect()))
        for card in self.cards:
            preview=card.findChild(PreviewWidget)
            if preview is not None:
                if preview.image is not None:p.drawImage(card.x()+14,card.y()+1,preview.image)
                else:
                    p.setPen(QtGui.QColor('#ddd'));p.drawText(QtCore.QRect(card.x()+14,card.y(),128,128),QtCore.Qt.AlignmentFlag.AlignCenter,'No portrait')
        p.end()


class RosterManager(W.QWidget):
    def __init__(self,main):
        super().__init__();self.main=main;self.rows=[];self.pool_rows=[];self.drag_token=uuid4().hex;self.active_drag=False;self.pending_refresh=False
        layout=W.QVBoxLayout(self);top=W.QHBoxLayout();layout.addLayout(top);top.addWidget(W.QLabel('Team'));self.team=W.QComboBox()
        for identity,name in sorted(main.roster.team_names().items(),key=lambda item:item[1]):self.team.addItem(f'{name} [{identity}]',identity)
        top.addWidget(self.team);top.addStretch();top.addWidget(W.QLabel('Changes are written with Save / Save As.'))
        scroll=W.QScrollArea();scroll.setWidgetResizable(True);self.court=Court(self);scroll.setWidget(self.court);layout.addWidget(scroll,3)
        split=W.QSplitter();layout.addWidget(split,2);left=W.QWidget();ll=W.QVBoxLayout(left);ll.addWidget(W.QLabel('Team roster — select a player, then click a court position or assign a slot.'))
        self.table=self.make_table(['Slot','Player','Position','#','OVR','PLAYERID'],'team');ll.addWidget(self.table)
        controls=W.QHBoxLayout();ll.addLayout(controls);self.slot=W.QComboBox()
        for i in range(15):self.slot.addItem(slot_label(i),i)
        controls.addWidget(self.slot);self.button(controls,'Assign / Swap',lambda:self.assign(self.slot.currentData()));self.button(controls,'Up',lambda:self.shift(-1));self.button(controls,'Down',lambda:self.shift(1))
        line=W.QHBoxLayout();ll.addLayout(line);self.destination=W.QComboBox()
        for i in range(self.team.count()):self.destination.addItem(self.team.itemText(i),self.team.itemData(i))
        line.addWidget(self.destination);self.button(line,'Move to team',self.move_out);split.addWidget(left)
        right=W.QWidget();rl=W.QVBoxLayout(right);self.search=W.QLineEdit();self.search.setPlaceholderText('Other teams: find a player, then drag into the roster or court');rl.addWidget(self.search);self.pool=self.make_table(['Player','Current team','OVR','PLAYERID'],'pool');rl.addWidget(self.pool);self.button(rl,'Add selected player to this team',self.add_player);split.addWidget(right)
        self.team.currentIndexChanged.connect(self.refresh);self.search.textChanged.connect(self.refresh_pool);self.refresh()
    def make_table(self,headers,kind):
        table=PlayerTable(self,kind,headers);table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows);table.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection);table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers);table.horizontalHeader().setStretchLastSection(True);return table
    def button(self,layout,text,callback):
        b=W.QPushButton(text);b.clicked.connect(lambda checked=False:callback());layout.addWidget(b);return b
    def name(self,row):
        p=self.main.roster.tables['players.dbf'];return f"{p.value(row,'FNAME')} {p.value(row,'NAME')}".strip()
    def refresh(self):
        p=self.main.roster.tables['players.dbf'];team=self.team.currentData();selected=self.selected()
        self.rows=sorted([i for i in range(len(p)) if p.integer(i,'TEAM')==team and p.value(i,'DELETED')!='True'],key=lambda i:(p.integer(i,'ROSTERPOS'),p.integer(i,'PLAYERID')))
        self.table.setRowCount(len(self.rows))
        for rr,row in enumerate(self.rows):
            pos=p.integer(row,'POSITION');values=[slot_label(p.integer(row,'ROSTERPOS')),self.name(row),POSITIONS[pos] if 0<=pos<5 else str(pos),p.value(row,'NUMBER'),p.value(row,'OVERALLRTG'),p.value(row,'PLAYERID')]
            for col,value in enumerate(values):self.table.setItem(rr,col,W.QTableWidgetItem(str(value)))
        if selected in self.rows:self.table.selectRow(self.rows.index(selected))
        self.court.update_players(self.rows);self.refresh_pool()
        enabled=p.has('ROSTERPOS') and not self.main.roster._special(team)
        self.court.setEnabled(enabled);self.slot.setEnabled(enabled)
    def refresh_pool(self):
        p=self.main.roster.tables['players.dbf'];names=self.main.roster.team_names();query=self.search.text().casefold()
        self.pool_rows=[i for i in range(len(p)) if p.integer(i,'TEAM')!=self.team.currentData() and p.value(i,'DELETED')!='True' and query in (self.name(i)+' '+p.value(i,'PLAYERID')).casefold()];self.pool.setRowCount(len(self.pool_rows))
        for rr,row in enumerate(self.pool_rows):
            for col,value in enumerate([self.name(row),names.get(p.integer(row,'TEAM'),str(p.integer(row,'TEAM'))),p.value(row,'OVERALLRTG'),p.value(row,'PLAYERID')]):self.pool.setItem(rr,col,W.QTableWidgetItem(value))
    def selected(self):
        i=self.table.currentRow();return self.rows[i] if 0<=i<len(self.rows) else None
    def apply(self,callback):
        if not self.main.commit_pending():return
        try:callback()
        except Exception as e:self.main.error(e);return
        self.main.roster_changed();self.main.setWindowModified(self.main.roster.dirty);self.pending_refresh=True
        if not self.active_drag:self.refresh();self.pending_refresh=False
        self.main.update_diagnostics()
    def assign(self,slot):
        row=self.selected()
        if row is not None:self.apply(lambda:self.main.roster.assign_slot(row,slot))
    def shift(self,direction):
        row=self.selected()
        if row is not None:
            slot=self.main.roster.tables['players.dbf'].integer(row,'ROSTERPOS')+direction
            if 0<=slot<=14:self.assign(slot)
    def move_out(self):
        row=self.selected()
        if row is not None:self.apply(lambda:self.main.roster.move_player(row,self.destination.currentData()))
    def add_player(self):
        i=self.pool.currentRow()
        if 0<=i<len(self.pool_rows):self.apply(lambda:self.main.roster.move_player(self.pool_rows[i],self.team.currentData()))

    def drag_mime(self,row):
        p=self.main.roster.tables['players.dbf'];mime=QtCore.QMimeData();mime.setData(MIME,json.dumps({'token':self.drag_token,'player_id':p.integer(row,'PLAYERID')}).encode());return mime
    def drag_row(self,mime):
        if not mime.hasFormat(MIME):return None
        raw=bytes(mime.data(MIME))
        if len(raw)>1024:return None
        try:data=json.loads(raw);pid=int(data['player_id'])
        except (ValueError,KeyError,TypeError):return None
        if data.get('token')!=self.drag_token:return None
        p=self.main.roster.tables['players.dbf'];rows=[r for r in range(len(p)) if p.integer(r,'PLAYERID')==pid and p.value(r,'DELETED')!='True']
        return rows[0] if len(rows)==1 else None
    def can_drop(self,mime):
        row=self.drag_row(mime)
        if row is None:return False
        roster=self.main.roster;team=self.team.currentData();p=roster.tables['players.dbf']
        return team in roster.team_names() and (p.integer(row,'TEAM')==team or roster._special(team) or roster.free_slot(team) is not None)
    def start_drag(self,source,row):
        drag=QtGui.QDrag(source);drag.setMimeData(self.drag_mime(row));self.active_drag=True
        try:drag.exec(QtCore.Qt.DropAction.MoveAction)
        finally:
            self.active_drag=False
            if self.pending_refresh:self.pending_refresh=False;self.refresh()
    def drop_player(self,mime,slot=None):
        row=self.drag_row(mime)
        if row is None:return False
        if not self.main.commit_pending():return False
        try:self.main.roster.place_player(row,self.team.currentData(),slot)
        except Exception as e:self.main.error(e);return False
        self.main.roster_changed();self.main.setWindowModified(self.main.roster.dirty);self.pending_refresh=True
        if not self.active_drag:self.pending_refresh=False;self.refresh()
        self.main.update_diagnostics();return True
