# SPDX-License-Identifier: GPL-3.0-only
import json
import csv
from decimal import Decimal
from datetime import date
from pathlib import Path
from PyQt6 import QtCore, QtGui, QtWidgets as W
from . import __version__, calculations as calc, tuning
from .roster import Roster
from .dbf import DbfError
from .assets import AssetStore
from .asset_widgets import PreviewWidget,AssetBrowser,Spec
from .icons import icon
from .diagnostics import describe
from .operation_dialogs import OperationDialog,BULK
from .lookups import TEAM_CODES,CONFERENCES,DIVISIONS,COACH_ENUMS,LocalizationCatalog,LookupNames
from .player_dialogs import PlayerTransferDialog
from .assets import atomic_write
from .field_controls import HeightCombo,ColorEditor,ColorDelegate,ENUMS,is_rgb,birth_towns,accessory_bindings

FIELDS=json.loads(Path(__file__).with_name('fields.json').read_text())
POSITIONS=['Center','Power Forward','Small Forward','Shooting Guard','Point Guard']
CONTRACT={
 'Current Contract':[('Annual salary','CASH_YEAR'),('Total salary','CASH_TOTAL'),('Annual raise (%)','CASH_RAISE'),('Original length','YEARS_LONG'),('Years left','YEARS_LEFT'),('Contract team','CASH_TEAM')],
 'Player Expectations':[('Preferred length','PREF_LEN'),('Negotiation target','MIN_TARGET'),('Re-sign expectation','CASHRESIGN')],
 'Dynasty State':[('Lowball count','LOWBALLED'),('Minimum contract','ISMINIMUM'),('Bird service counter','BIRDRIGHTS'),('Default team','DFLTTEAM')],
 'Trade AI':[('Offense tier','OFFVALUE'),('Defense tier','DEFVALUE'),('Raw offense (05)','RAWOFFVAL'),('Raw defense (05)','RAWDEFVAL')]}


class TableModel(QtCore.QAbstractTableModel):
    edited=QtCore.pyqtSignal(int,str)
    failed=QtCore.pyqtSignal(str)
    def __init__(self,table,columns=None,parent=None,label_getter=None):
        super().__init__(parent);self.table=table;self.columns=list(columns or [f.name for f in table.fields]);self.label_getter=label_getter
        if label_getter:self.columns.append('LOOKUP NAME')
    def rowCount(self,parent=QtCore.QModelIndex()):return 0 if parent.isValid() else len(self.table)
    def columnCount(self,parent=QtCore.QModelIndex()):return 0 if parent.isValid() else len(self.columns)
    def data(self,index,role=QtCore.Qt.ItemDataRole.DisplayRole):
        if index.isValid() and self.columns[index.column()]=='LOOKUP NAME':
            label=self.label_getter(index.row())
            return label.casefold() if role==QtCore.Qt.ItemDataRole.UserRole else label if role in (QtCore.Qt.ItemDataRole.DisplayRole,QtCore.Qt.ItemDataRole.ToolTipRole) else None
        if index.isValid() and role in (QtCore.Qt.ItemDataRole.DecorationRole,QtCore.Qt.ItemDataRole.ToolTipRole):
            field=self.columns[index.column()]
            if is_rgb(self.table,field):
                n=self.table.integer(index.row(),field)
                if 0<=n<=0xffffff:return QtGui.QColor.fromRgb(n) if role==QtCore.Qt.ItemDataRole.DecorationRole else f'#{n:06X} · {n} · Double-click to choose a color'
        if index.isValid() and role==QtCore.Qt.ItemDataRole.UserRole:
            field=self.table.by_name[self.columns[index.column()].upper()]
            value=self.table.value(index.row(),field.name)
            if field.type in ('N','F'):
                try:return float(Decimal(value))
                except Exception:return float('-inf')
            return value.casefold()
        if index.isValid() and role in (QtCore.Qt.ItemDataRole.DisplayRole,QtCore.Qt.ItemDataRole.EditRole):return self.table.value(index.row(),self.columns[index.column()])
        return None
    def headerData(self,section,orientation,role=QtCore.Qt.ItemDataRole.DisplayRole):
        if role!=QtCore.Qt.ItemDataRole.DisplayRole:return None
        return self.columns[section] if orientation==QtCore.Qt.Orientation.Horizontal else str(section+1)
    def flags(self,index):
        flags=super().flags(index)
        if index.isValid() and self.columns[index.column()]=='LOOKUP NAME':return flags
        if index.isValid() and self.table.by_name[self.columns[index.column()].upper()].type in ('C','D','L','N','F'):flags|=QtCore.Qt.ItemFlag.ItemIsEditable
        return flags
    def setData(self,index,value,role=QtCore.Qt.ItemDataRole.EditRole):
        if role!=QtCore.Qt.ItemDataRole.EditRole or not index.isValid():return False
        field=self.columns[index.column()]
        if field=='LOOKUP NAME':return False
        try:self.table.set(index.row(),field,value)
        except Exception as e:self.failed.emit(str(e));return False
        self.dataChanged.emit(index,index);self.edited.emit(index.row(),field);return True
    def refresh_row(self,row):
        if self.columns:self.dataChanged.emit(self.index(row,0),self.index(row,len(self.columns)-1))


class PlayerFilter(QtCore.QSortFilterProxyModel):
    def __init__(self,parent=None):super().__init__(parent);self.setSortRole(QtCore.Qt.ItemDataRole.UserRole);self.query='';self.team=None
    def filterAcceptsRow(self,row,parent):
        p=self.sourceModel().table
        if p.value(row,'DELETED')=='True':return False
        if self.team is not None and p.integer(row,'TEAM')!=self.team:return False
        text=' '.join(p.value(row,f) for f in ('FNAME','NAME','PLAYERID','PLAYERPKG')).casefold()
        return self.query.casefold() in text


class TeamRowFilter(QtCore.QSortFilterProxyModel):
    def __init__(self,parent=None):super().__init__(parent);self.team=None
    def filterAcceptsRow(self,row,parent):
        return (self.team is None or self.sourceModel().table.integer(row,'TEAM')==self.team) and super().filterAcceptsRow(row,parent)


class NewPlayerDialog(W.QDialog):
    def __init__(self,roster,selected,parent=None):
        super().__init__(parent);self.setWindowTitle('Create New Player');self.resize(540,620)
        self.roster=roster;self.selected=selected
        layout=W.QVBoxLayout(self);form=W.QFormLayout();layout.addLayout(form)
        self.mode=W.QComboBox();self.mode.addItem('From scratch',False)
        if selected is not None and roster.appearance_row(selected) is not None:self.mode.addItem('Use selected player as template',True)
        form.addRow('Create from',self.mode)
        self.inputs={}
        for label,key,text in [('First name','first','New'),('Last name','last','Player'),('Player package','package','')]:
            edit=W.QLineEdit(text);self.inputs[key]=edit;form.addRow(label,edit)
        self.team=W.QComboBox()
        for team,name in sorted(roster.team_names().items(),key=lambda v:v[1]):self.team.addItem(f'{name} [{team}]',team)
        for i in range(self.team.count()):
            if 'free agent' in self.team.itemText(i).lower():self.team.setCurrentIndex(i);break
        form.addRow('Team',self.team)
        self.position=W.QComboBox();self.position.addItems(POSITIONS);form.addRow('Position',self.position)
        for label,key,lo,hi,default in [('Starting rating','rating',0,99,50),('Jersey number','number',0,99,0),('Height','height',60,96,78),('Weight (lb)','weight',100,450,220)]:
            edit=HeightCombo() if key=='height' else W.QSpinBox()
            if key!='height':edit.setRange(lo,hi)
            edit.setValue(default);self.inputs[key]=edit;form.addRow(label,edit)
        self.birth=W.QDateEdit(QtCore.QDate(1985,1,1));self.birth.setDisplayFormat('yyyy-MM-dd');self.birth.setCalendarPopup(True);self.birth.setDateRange(QtCore.QDate(1940,1,1),QtCore.QDate(2010,12,31));form.addRow('Birth date',self.birth)
        self.hand=W.QComboBox();self.hand.addItems(['Right handed','Left handed']);form.addRow('Handedness',self.hand)
        self.fss=W.QCheckBox('Enable recommended FSS if eligible');self.fss.setChecked(roster.game!='05');self.fss.setEnabled(roster.game!='05');form.addRow(self.fss)
        details='Derived fields are calculated automatically.' if roster.game in ('05','06') else 'Overall and derived fields are calculated automatically. Valid template dunk choices are kept. Set the game folder for custom package limits.'
        note=W.QLabel('From scratch uses independent records. Assign a face or player package after creation. '+details);note.setWordWrap(True);layout.addWidget(note)
        buttons=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel);buttons.button(W.QDialogButtonBox.StandardButton.Ok).setText('Create Player');buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        self.mode.currentIndexChanged.connect(self.update_mode);self.update_mode()
    def update_mode(self):
        copy=self.mode.currentData();self.inputs['rating'].setEnabled(not copy)
        p=self.roster.tables['players.dbf'];a=self.roster.tables.get('appearance.dbf');row=self.selected;ar=self.roster.appearance_row(row) if row is not None else None
        self.position.setCurrentIndex(max(0,min(4,p.integer(row,'POSITION'))) if copy else 4)
        for key,field,table,index,default in [('number','NUMBER',p,row,0),('height','HEIGHT',a,ar,78),('weight','WEIGHT',a,ar,220)]:self.inputs[key].setValue(table.integer(index,field,default) if copy else default)
        self.hand.setCurrentIndex(max(0,min(1,p.integer(row,'HAND'))) if copy else 0)
    def values(self):
        result={key:(widget.text() if isinstance(widget,W.QLineEdit) else widget.value()) for key,widget in self.inputs.items()}
        result.update(team=self.team.currentData(),position=self.position.currentIndex(),birth=self.birth.date().toPyDate(),hand=self.hand.currentIndex(),fss=self.fss.isChecked())
        return result,self.selected if self.mode.currentData() else None


class MainWindow(W.QMainWindow):
    def __init__(self):
        super().__init__();QtCore.QThreadPool.globalInstance().setMaxThreadCount(max(1,min(4,QtCore.QThread.idealThreadCount())));self.settings=QtCore.QSettings('NBA Live Creation Studio','PyQt6');self.asset_stores={};self.asset_store_override=None;self.roster=None;self.current_player=None;self.trade_data=None;self.cash_data=None;self.player_editor_dirty=False;self._name_key=None;self._name_resolver=None;self._catalog=None;self.toolbar_actions={};self.record_actions={}
        self.setWindowTitle(f'NBA Live Creation Studio — PyQt6 {__version__}[*]');self.resize(1450,900)
        toolbar=self.addToolBar('Roster');toolbar.setMovable(False)
        self.game=W.QComboBox()
        for game in ('05','06','07','08'):
            self.game.addItem('NBA Live '+('2005' if game=='05' else game),game)
        self.game.setCurrentIndex(1);toolbar.addWidget(self.game)
        self.action(toolbar,'Open Roster…',self.open_roster);self.action(toolbar,'Save',self.save);self.action(toolbar,'Save As…',lambda:self.save(True));self.action(toolbar,'Changes',self.show_changes);self.action(toolbar,'Validate',self.validate)
        toolbar.addSeparator();self.action(toolbar,'New Player…',self.new_player)
        actions=W.QToolButton();actions.setText('Player Actions');actions.setPopupMode(W.QToolButton.ToolButtonPopupMode.InstantPopup);menu=W.QMenu(actions);self.player_actions={}
        for title,callback in [('Duplicate Player…',self.duplicate_player),('Export Player Package…',self.export_player),('Import Player Package…',self.import_player),('Remove Player…',self.remove_player),('Restore Removed Player…',self.restore_player)]:
            action=menu.addAction(title);action.triggered.connect(lambda checked=False,cb=callback:cb());self.player_actions[title]=action;action.setEnabled(False)
        actions.setMenu(menu);toolbar.addWidget(actions);self.action(toolbar,'Game Folder…',self.choose_game_dir);self.action(toolbar,'Reload Names',self.reload_lookup_names)
        self.game.currentIndexChanged.connect(self.game_changed)
        self.navigation=W.QTabBar();self.navigation.setExpanding(False);self.navigation.setIconSize(QtCore.QSize(32,32));self.navigation.setMinimumHeight(54);self.navigation.setUsesScrollButtons(True)
        for title,kind in [('Players','players'),('Teams','teams'),('Coaches','coaches'),('Jerseys','jerseys'),('DBF Tables','tables'),('Trade / Salary','trade'),('Assets','assets'),('Roster Manager','teams'),('Bulk Tools','tables')]:self.navigation.addTab(icon(kind),title)
        self.pages=W.QStackedWidget();self.navigation.currentChanged.connect(self.pages.setCurrentIndex);self.navigation.currentChanged.connect(self.page_activated)
        central=W.QWidget();vertical=W.QVBoxLayout(central);vertical.setContentsMargins(6,2,6,6);vertical.addWidget(self.navigation);vertical.addWidget(self.pages,1);self.setCentralWidget(central)

        self.build_empty();self.navigation.setCurrentIndex(0)
        menu=self.menuBar().addMenu('Help');about=menu.addAction('About / License');about.triggered.connect(lambda:W.QMessageBox.about(self,'About',f'NBA Live Creation Studio PyQt6 {__version__}\nGPL-3.0-only. See LICENSE and THIRD_PARTY_NOTICES.md.\nRoster editing, calculations and UI asset previews.'))
        tools=self.menuBar().addMenu('Other Tools')
        self.convert_action=tools.addAction('NBA 2K14 Roster Converter…')
        self.convert_action.triggered.connect(self.open_converter)
        for title in ('Headshape Wizard','Jersey Editor','Audio Studio'):tools.addAction(title).setEnabled(False)
        self.desktop_menus();self.refresh_player_actions()
        self.statusBar().showMessage('Open a roster folder to begin.')
    def roster_changed(self):
        # Only data changed: physical source rows and proxy identities remain stable.
        p=self.player_model
        if p.rowCount() and p.columnCount():p.dataChanged.emit(p.index(0,0),p.index(p.rowCount()-1,p.columnCount()-1))
        self.player_editor_dirty=True
    def page_activated(self,index):
        if index==0 and self.player_editor_dirty:
            self.player_editor_dirty=False;self.build_player_editor()
        if index==7 and hasattr(self,'manager'):self.manager.refresh()
        if index==3 and self.pages.count()>3:
            for preview in self.pages.widget(3).findChildren(PreviewWidget):preview.reload()
    def action(self,bar,label,callback):
        action=QtGui.QAction(label,self);action.triggered.connect(lambda checked=False:callback());bar.addAction(action);self.toolbar_actions[label]=action;return action
    def error(self,error):W.QMessageBox.warning(self,'Creation Studio',str(error))
    def build_empty(self):
        while self.pages.count():
            page=self.pages.widget(0);self.pages.removeWidget(page);page.deleteLater()
        for _ in range(9):
            label=W.QLabel('Open a roster folder to begin.');label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);self.pages.addWidget(label)
    def commit_pending(self):
        widget=W.QApplication.focusWidget()
        while widget is not None:
            if hasattr(widget,'studio_finish'):return widget.studio_finish()
            widget=widget.parentWidget()
        return True
    def confirm_discard(self):
        if not self.commit_pending():return False
        if self.roster and self.roster.dirty:
            choice=W.QMessageBox.warning(self,'Unsaved changes','Save changes before continuing?',W.QMessageBox.StandardButton.Save|W.QMessageBox.StandardButton.Discard|W.QMessageBox.StandardButton.Cancel,W.QMessageBox.StandardButton.Save)
            if choice==W.QMessageBox.StandardButton.Save:self.save();return not self.roster.dirty
            return choice==W.QMessageBox.StandardButton.Discard
        return True
    def open_converter(self):
        game=self.game.currentData()
        if game in ('05','06'):
            from .converter.dialog import ConverterDialog
            dialog=ConverterDialog(game,self)
            if dialog.exec() and dialog.output and self.confirm_discard():
                try:
                    self.load_folder(dialog.output)
                    self.navigation.setCurrentIndex(0)
                except Exception as exc:self.error(exc)
            dialog.deleteLater()
    def game_changed(self):
        game=self.game.currentData()
        if self.roster and game!=self.roster.game and '08' in (self.roster.game,game):
            if not self.confirm_discard():
                with QtCore.QSignalBlocker(self.game):
                    self.game.setCurrentIndex(self.game.findData(self.roster.game))
                return
            self.roster=None;self.current_player=None;self.player_editor_dirty=False
            self.navigation.setCurrentIndex(0)
            if hasattr(self,'manager'):del self.manager
            self.build_empty();self.setWindowModified(False);self.refresh_player_actions()
            self.statusBar().showMessage('Open a roster for the selected game.')
        self.work_ethic_action.setEnabled(game == '06')
        self.logo_action.setEnabled(game in ('05','06','07','08'))
        self.convert_action.setEnabled(game in ('05','06'))
        self.trade_data=self.cash_data=None
        if self.roster:
            self.roster.game=game;self.sync_game_dir();self.rebuild()
    def default_roster_dir(self):
        documents=QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.StandardLocation.DocumentsLocation)
        folder=self.game.currentText().upper()
        return Path(documents or str(Path.home()/'Documents'))/folder/'saves'
    def open_roster(self):
        if not self.confirm_discard():return
        selected=W.QFileDialog.getExistingDirectory(self,'Open roster folder',str(self.default_roster_dir()))
        if not selected:return
        folder=Path(selected)
        if not any(p.name.lower()=='players.dbf' for p in folder.iterdir() if p.is_file()):
            matches=sorted({p.parent for p in folder.rglob('*') if p.is_file() and p.name.lower()=='players.dbf'})
            if len(matches)==1:folder=matches[0]
            elif matches:
                choice,ok=W.QInputDialog.getItem(self,'Choose roster','Roster folder',[str(p) for p in matches],editable=False)
                if not ok:return
                folder=Path(choice)
        try:self.load_folder(folder)
        except Exception as e:self.error(e)
    def load_folder(self,folder):
        roster=Roster(folder,self.game.currentData())
        detected=roster.game!=self.game.currentData()
        if detected:
            with QtCore.QSignalBlocker(self.game):
                self.game.setCurrentIndex(self.game.findData(roster.game))
        self.work_ethic_action.setEnabled(roster.game == '06')
        self.logo_action.setEnabled(roster.game in ('05','06','07','08'))
        self.convert_action.setEnabled(roster.game in ('05','06'))
        if detected:self.trade_data=self.cash_data=None
        self.player_editor_dirty=False
        self.roster=roster;self.sync_game_dir();self.current_player=next((i for i in range(len(roster.tables['players.dbf'])) if roster.tables['players.dbf'].value(i,'DELETED')!='True'),None)
        self.rebuild();self.setWindowModified(False)
        self.statusBar().showMessage(('Detected NBA Live 08 shooting fields • ' if detected else '')+str(roster.folder))
    def rebuild(self):
        while self.pages.count():
            widget=self.pages.widget(0);self.pages.removeWidget(widget);widget.deleteLater()
        self.pages.addWidget(self.players_page())
        for key in ['teams.dbf','coaches.dbf','teamgear.dbf']:self.pages.addWidget(self.table_page(key))
        self.pages.addWidget(self.raw_page());self.pages.addWidget(self.diagnostics_page());self.pages.addWidget(AssetBrowser(self.asset_store,self.choose_game_dir,self))
        from .roster_manager import RosterManager
        self.manager=RosterManager(self);self.pages.addWidget(self.manager);self.pages.addWidget(self.bulk_page())
        self.pages.setCurrentIndex(max(0,self.navigation.currentIndex()));self.refresh_player_actions()
    def players_page(self):
        page=W.QWidget();layout=W.QVBoxLayout(page);filters=W.QHBoxLayout();layout.addLayout(filters)
        search=W.QLineEdit();search.setPlaceholderText('Search player name, ID or package');filters.addWidget(search,1)
        teams=W.QComboBox();teams.addItem('All teams',None)
        for team,name in sorted(self.roster.filter_teams('players.dbf').items(),key=lambda v:v[1]):teams.addItem(f'{name} [{team}]',team)
        filters.addWidget(teams)
        splitter=W.QSplitter();layout.addWidget(splitter,1)
        p=self.roster.tables['players.dbf'];columns=[f for f in ['PLAYERID','FNAME','NAME','TEAM','POSITION','NUMBER','OVERALLRTG'] if p.has(f)]
        self.player_model=TableModel(p,columns,self);self.player_model.failed.connect(self.error);self.player_model.edited.connect(lambda row,field:self.after_edit('players.dbf',row,field))
        self.player_proxy=PlayerFilter(self);self.player_proxy.setSourceModel(self.player_model)
        self.player_table=W.QTableView();self.player_table.setModel(self.player_proxy);self.player_table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows);self.player_table.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection);self.player_table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers);self.player_table.setSortingEnabled(True);self.player_table.horizontalHeader().setStretchLastSection(True);splitter.addWidget(self.player_table)
        self.editor=W.QTabWidget();splitter.addWidget(self.editor);splitter.setSizes([520,900]);splitter.setStretchFactor(1,1)
        def filter_players():self.player_proxy.query=search.text();self.player_proxy.team=teams.currentData();self.player_proxy.invalidateFilter()
        search.textChanged.connect(filter_players);teams.currentIndexChanged.connect(filter_players)
        self.player_table.selectionModel().currentRowChanged.connect(self.player_selected)
        self.player_table.sortByColumn(0,QtCore.Qt.SortOrder.AscendingOrder)
        self.select_player(self.current_player);return page
    def select_player(self,row):
        if row is None:self.build_player_editor();return
        index=self.player_proxy.mapFromSource(self.player_model.index(row,0))
        if index.isValid():self.player_table.setCurrentIndex(index);self.player_table.scrollTo(index)
        else:self.current_player=row;self.build_player_editor()
    def player_selected(self,current,previous):
        if current.isValid():self.current_player=self.player_proxy.mapToSource(current).row();self.build_player_editor();self.update_diagnostics()
    def field_widget(self,table,row,field,key):
        f=table.by_name[field.upper()];value=table.value(row,field)
        def commit(value):
            snapshot=table.snapshot()
            try:
                table.set(row,field,value)
                if key=='players.dbf' and self.roster.game=='06' and field in calc.RATINGS+['POSITION']:
                    info=calc.fss(table,row,True,False)
                    for name,val in [('VALIDSSTAR',info['valid']),('SUPERSTAR',info['active'])]:
                        if table.has(name):table.set(row,name,val)
                    for bit,pack in [(4,19),(32,18),(2,20),(64,21)]:
                        if info['active']&bit and table.has('DUNKPACK'):table.set(row,'DUNKPACK',pack);break
                if key=='players.dbf' and self.roster.game in ('07','08') and field in calc.RATINGS+['POSITION']:
                    self.roster.later_fss(row,activate=bool(table.integer(row,'SUPERSTAR')))
                self.after_edit(key,row,field)
            except Exception as e:table.restore(snapshot);self.error(e);return False
            return True
        if is_rgb(table,field):return ColorEditor(table,row,field,commit,self.error,self)
        if field in ('BIRTHDATE','INJURYDATE','RECOVRDATE'):
            control=W.QDateEdit();control.setCalendarPopup(True);control.setKeyboardTracking(False);control.setDisplayFormat('yyyy-MM-dd');sentinel=QtCore.QDate(1,1,1);control.setDateRange(sentinel,QtCore.QDate(2100,12,31));control.setSpecialValueText('Not set')
            current=QtCore.QDate.fromString(value.zfill(8),'yyyyMMdd');control.setDate(current if current.isValid() else sentinel);control.setToolTip(field+': '+value)
            if not current.isValid():control.calendarWidget().setCurrentPage(1985,1)
            def date_changed(d):
                if not commit(0 if d==sentinel else int(d.toString('yyyyMMdd'))):
                    blocker=QtCore.QSignalBlocker(control);control.setDate(QtCore.QDate.fromString(table.value(row,field).zfill(8),'yyyyMMdd') if table.integer(row,field) else sentinel);del blocker
            control.dateChanged.connect(date_changed)
            control.studio_finish=lambda:(control.interpretText() or True)
            return control
        if field=='HEIGHT':
            control=HeightCombo();control.setValue(table.integer(row,field))
            def finish_height():
                try:n=control.value()
                except ValueError as e:self.error(e);control.setValue(table.integer(row,field));return False
                if n!=table.integer(row,field) and not commit(n):control.setValue(table.integer(row,field));return False
                return True
            control.studio_finish=finish_height;control.lineEdit().editingFinished.connect(finish_height);control.activated.connect(lambda:finish_height());return control
        choices=None
        if key=='appearance.dbf' and field in ENUMS:choices=[(name,i) for i,name in enumerate(ENUMS[field])]
        elif key=='appearance.dbf' and field=='BODYTYPE':
            if self.roster.game=='05':
                from .body05 import LABELS
                choices=[(f'{label} [{i}]',i) for i,label in enumerate(LABELS)]
            else:
                ids=sorted({table.integer(i,field) for i in range(len(table))}|{3})
                choices=[(('Custom / player-specific body' if i==3 else f'Body type {i}'),i) for i in ids]
        elif key=='appearance.dbf' and field in ('EYECOLOR','FACE'):
            ids=sorted({table.integer(i,field) for i in range(len(table))}|{table.integer(row,field)})
            choices=[(f"{field.replace('BODYTYPE','Body type').replace('EYECOLOR','Eye color').replace('FACE','Face')} {i}",i) for i in ids]
        elif key=='appearance.dbf' and field=='SHORTSHORT':choices=[('Long',False if f.type=='L' else 0),('Short',True if f.type=='L' else 1)]
        elif key=='teamgear.dbf' and field=='NECKTYPE':
            labels=['Round Neck','V-Neck','T-Neck','V-Neck — Wide Shoulders','V-Neck — Triangle Detail']
            if self.roster.game in ('07','08'):labels.append('Round Neck — Wide Shoulders')
            choices=[(name,i) for i,name in enumerate(labels)]
        elif key=='teamgear.dbf' and field=='NAMETYPE':choices=[('Name arched over number',0),('Name horizontal over number',1)]
        elif key=='teams.dbf' and field=='TEAMCODE':choices=[(name,i) for i,name in enumerate(TEAM_CODES)]
        elif key=='teams.dbf' and field in ('CONFERENCE','CONF'):choices=[(name,i) for i,name in enumerate(CONFERENCES)]
        elif key=='teams.dbf' and field=='DIVISION':choices=[(name,i) for i,name in enumerate(DIVISIONS)]
        elif key=='coaches.dbf' and field in COACH_ENUMS:choices=[(name,i) for i,name in enumerate(COACH_ENUMS[field])]
        elif key=='teamgear.dbf' and field=='JERSEYTYPE':
            labels=['Home Jersey','Away Jersey','Alternate Jersey','Classic Jersey (Home)','Classic Jersey (Away)','Classic Jersey (Alternate)','Practice Jersey (Away)','Practice Jersey (Home)']
            if self.roster.game=='07':labels.append('Europe Live Jersey')
            choices=[(name,i) for i,name in enumerate(labels)]
        elif key=='teamgear.dbf' and field=='ISUNLOCKED' and f.type!='L':choices=[('False',0),('True',1)]
        elif field=='INJURYID' and 'injury.dbf' in self.roster.tables:
            injuries=self.roster.tables['injury.dbf'];identity='INJURYID' if injuries.has('INJURYID') else 'ID';choices=[('None [0]',0)]
            if injuries.has(identity):
                for i in range(len(injuries)):
                    n=injuries.integer(i,identity)
                    if n==0 or injuries.value(i,'DELETED')=='True':continue
                    label=injuries.value(i,'NAME') or (self.lookup_names().catalog.lookup('TXT_CZ_',injuries.integer(i,'LOCID')) if injuries.has('LOCID') else '') or f'Injury {n}'
                    extras=[f'{field} {injuries.value(i,field)}' for field in ('BODYAREA','DURATION') if injuries.has(field)]
                    choices.append((label+(' · '+', '.join(extras) if extras else '')+f' [{n}]',n))
        elif field=='LOCATIONID':
            locations=self.roster.tables.get('location.dbf',self.roster.tables.get('locations.dbf'));choices=[]
            if locations is not None:
                identity='LOCATIONID' if locations.has('LOCATIONID') else 'ID'
                if locations.has(identity):
                    for i in range(len(locations)):
                        if locations.value(i,'DELETED')=='True':continue
                        label=', '.join(v for v in (locations.value(i,'CITY'),locations.value(i,'STATE')) if v);arena=locations.value(i,'STADIUM')
                        if arena:label+=((' — ' if label else '')+arena)
                        loc=locations.integer(i,identity);choices.append((f'{label or "Location"} [{loc}]',loc))
                choices.sort(key=lambda item:item[0].casefold())
        elif field=='BTOWNID':choices=birth_towns(self.roster)
        elif field=='ROSTERPOS':
            from .roster_manager import slot_label
            choices=[(slot_label(i),i) for i in range(15)]
        elif key=='players.dbf' and field=='HAND':choices=[('Right Handed',0),('Left Handed',1)]
        elif key=='players.dbf' and field=='SHOELIMIT':choices=[(name,i) for i,name in enumerate(['None','Nike / Jordan Brand','Adidas','Reebok'])]
        elif field in ('POSITION','POSITION2'):choices=[(name,i) for i,name in enumerate(POSITIONS)]
        elif field in ('TEAM','ORIGTEAM','CASH_TEAM','DFLTTEAM','DRAFTEDBY'):choices=[(f'{name} [{i}]',i) for i,name in sorted(self.roster.team_names().items(),key=lambda v:v[1])]
        elif field=='SCHOOLNUM':
            with Path(__file__).with_name('colleges.csv').open(encoding='utf-8-sig',newline='') as source:
                schools=list(csv.DictReader(source))
            choices=sorted([(f"{r['SCHOOLNAME']} [{r['SCHOOLID']}]",int(r['SCHOOLID'])) for r in schools if self.roster.game!='05' or r['IS05'].strip().upper()=='TRUE'],key=lambda item:item[0].casefold())
        elif (key=='appearance.dbf' and field in ('EYEWEAR','HEADWEAR','SOCKS','HOMESHOE','AWAYSHOE')) or (key=='teamgear.dbf' and field=='SHOE'):
            key_table={'EYEWEAR':'eyeacc.dbf','HEADWEAR':'headacc.dbf','SOCKS':'sockacc.dbf','HOMESHOE':'shoesacc.dbf','AWAYSHOE':'shoesacc.dbf','SHOE':'shoesacc.dbf'}[field]
            if key_table in self.roster.tables:
                lookup=self.roster.tables[key_table];choices=[(f"{self.lookup_names().name(key_table,i)} [{lookup.integer(i,'ID')}]",lookup.integer(i,'ID')) for i in range(len(lookup)) if lookup.value(i,'DELETED')!='True']
        elif f.type=='L':choices=[('False',False),('True',True)]
        if choices is not None:
            box=W.QComboBox();box.setSizeAdjustPolicy(W.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);box.setMinimumContentsLength(22)
            for label,data in choices:box.addItem(label,data)
            if field in ('EYEWEAR','HEADWEAR','SOCKS','HOMESHOE','AWAYSHOE','SHOE') and key!='coaches.dbf':box.setProperty('lookup_table',{'EYEWEAR':'eyeacc.dbf','HEADWEAR':'headacc.dbf','SOCKS':'sockacc.dbf','HOMESHOE':'shoesacc.dbf','AWAYSHOE':'shoesacc.dbf','SHOE':'shoesacc.dbf'}[field])
            if field in ('SCHOOLNUM','BTOWNID','LOCATIONID','INJURYID','HOMESHOE','AWAYSHOE','SHOE'):
                box.setEditable(True);box.setInsertPolicy(W.QComboBox.InsertPolicy.NoInsert);box.completer().setFilterMode(QtCore.Qt.MatchFlag.MatchContains);box.completer().setCompletionMode(W.QCompleter.CompletionMode.PopupCompletion)
            target=(value=='True') if f.type=='L' else table.integer(row,field)
            match=box.findData(target)
            if (f.type=='L' and not value) or match<0:box.insertItem(0,f'Unassigned / raw: {value}',value);match=0
            box.setCurrentIndex(match)
            def changed():
                if not commit(box.currentData()):
                    block=QtCore.QSignalBlocker(box);box.setCurrentIndex(match);del block
            box.currentIndexChanged.connect(changed)
            if key=='appearance.dbf' and field in ('EYEWEAR','HEADWEAR','SOCKS','HOMESHOE','AWAYSHOE'):
                wrapper=W.QWidget();hl=W.QHBoxLayout(wrapper);hl.setContentsMargins(0,0,0,0);hl.addWidget(box,1);preview=PreviewWidget('Preview',lambda r=row,f=field:self.accessory_spec(r,f),self.asset_store,self.choose_game_dir,wrapper,compact=True);hl.addWidget(preview);return wrapper
            return box
        edit=W.QLineEdit(value);edit.setReadOnly(f.type not in ('C','D','N','F'));edit.setToolTip(f'{f.name}: {f.type}, {f.length} bytes')
        def finish():
            if key=='players.dbf' and self.roster.game=='08' and (field.startswith('HOTSPOT_') or field in ('GOTOMOVE','GTMHOTSPOT','SIGSHT1')):
                raw=edit.text().strip()
                if raw!=table.value(row,field) and raw and not (raw.isascii() and raw.isdecimal()):
                    edit.setText(table.value(row,field))
                    self.error(f'{field} requires a nonnegative whole number or a blank value.')
                    return False
            if edit.text()!=table.value(row,field) and not commit(edit.text()):
                edit.setText(table.value(row,field));return False
            edit.setModified(False);return True
        edit.studio_finish=finish;edit.setProperty('dbf_field',field)
        edit.editingFinished.connect(finish);return edit
    def form(self,key,row,fields):
        content=W.QWidget();layout=W.QFormLayout(content);layout.setFieldGrowthPolicy(W.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        table=self.roster.tables[key];editors={}
        for label,field in fields:
            if table.has(field):
                control=self.field_widget(table,row,field,key);control.setObjectName(field);layout.addRow(label,control);editors[field]=control
        if key=='appearance.dbf':
            for style,colours,count in accessory_bindings():
                box=editors.get(style)
                if not isinstance(box,W.QComboBox):continue
                def update(box=box,colours=colours,count=count):
                    try:enabled=count(int(box.currentData()))
                    except (ValueError,TypeError):enabled=len(colours)
                    for i,name in enumerate(colours):
                        widget=editors.get(name)
                        if widget is not None:
                            widget.setEnabled(i<enabled);label=layout.labelForField(widget)
                            if label is not None:label.setEnabled(i<enabled)
                update();box.currentIndexChanged.connect(lambda index,update=update:update())
        scroll=W.QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(content);return scroll
    def refresh_body05(self,note=None):
        from .body05 import describe_body
        notes=[note] if note is not None else self.editor.findChildren(W.QLabel,'body05_note')
        for label in notes:
            package=self.roster.tables['players.dbf'].value(label.property('player_row'),'PLAYERPKG')
            value=self.roster.tables['appearance.dbf'].value(label.property('appearance_row'),'BODYTYPE')
            label.setText(describe_body(value,package,self.asset_store()))

    def appearance_page(self,row,appearance_row):
        page=W.QWidget();layout=W.QVBoxLayout(page);layout.setContentsMargins(0,0,0,0)
        if self.roster.game in ('05','06','07','08'):
            package=self.roster.tables['players.dbf'].value(row,'PLAYERPKG').strip() or '<PLAYERPKG>'
            note=W.QLabel(f'BODYTYPE 3 uses player-specific models player_{package}B.ebo and player_{package}D.ebo.')
            if self.roster.game=='05':
                note.setObjectName('body05_note')
                note.setProperty('player_row',row)
                note.setProperty('appearance_row',appearance_row)
                self.refresh_body05(note)
            note.setTextFormat(QtCore.Qt.TextFormat.PlainText)
            note.setWordWrap(True);note.setProperty('custom_body_note',True);layout.addWidget(note)
        layout.addWidget(self.form('appearance.dbf',appearance_row,FIELDS['appearance']),1);return page
    def build_player_editor(self):
        if not hasattr(self,'editor'):return
        self.player_editor_dirty=False;self.refresh_player_actions()
        old=self.editor.tabText(self.editor.currentIndex()) if self.editor.currentIndex()>=0 else ''
        while self.editor.count():
            widget=self.editor.widget(0);self.editor.removeTab(0);widget.deleteLater()
        row=self.current_player
        if row is None:return
        general=W.QWidget();horizontal=W.QHBoxLayout(general);horizontal.setContentsMargins(0,0,0,0);horizontal.addWidget(self.form('players.dbf',row,FIELDS['playerGeneral']),1)
        portrait=PreviewWidget('Player Portrait',lambda r=row:self.portrait_spec(r),self.asset_store,self.choose_game_dir,general);horizontal.addWidget(portrait,0,QtCore.Qt.AlignmentFlag.AlignTop)
        self.editor.addTab(general,'General');self.editor.addTab(self.form('players.dbf',row,FIELDS['ratings']),'Ratings')
        contract=W.QTabWidget()
        for title,fields in CONTRACT.items():contract.addTab(self.form('players.dbf',row,fields),title)
        self.editor.addTab(contract,'Contract')
        for title,name in [('Draft / Injury','draftInjuryFields'),('Style','styleFields'),('Flags','flagFields')]:self.editor.addTab(self.form('players.dbf',row,FIELDS[name]),title)
        ar=self.roster.appearance_row(row)
        if ar is not None:self.editor.addTab(self.appearance_page(row,ar),'Appearance')
        if self.roster.game=='08':
            from .shooting import shooting_page
            self.editor.addTab(shooting_page(self,row),'Hot Spots / Moves')
        specific={'05':'specific05','06':'specific06','07':'specific07','08':'specific07'}[self.roster.game]
        self.editor.addTab(self.form('players.dbf',row,FIELDS[specific]),'Game Specific')
        tools=W.QWidget();vl=W.QVBoxLayout(tools)
        for label,mode,force in [('Calculate Overall','overall',False),('Calculate Derived Fields / Overall','all',False),('Enable Recommended FSS','fss',True)]:
            button=W.QPushButton(label);button.setEnabled(mode!='fss' or self.roster.game!='05');button.clicked.connect(lambda checked=False,m=mode,f=force:self.run_auto(m,f));vl.addWidget(button)
        if self.roster.game in ('07','08'):
            button=W.QPushButton('Choose Dunk Packages...')
            button.clicked.connect(self.choose_dunks)
            vl.addWidget(button)
        for title,callback in [('Duplicate Player…',self.duplicate_player),('Export Player Package…',self.export_player),('Import Player Package…',self.import_player),('Remove Player…',self.remove_player),('Restore Removed Player…',self.restore_player)]:
            button=W.QPushButton(title);button.clicked.connect(lambda checked=False,cb=callback:cb());vl.addWidget(button)
        move=W.QPushButton('Move to Team…');move.clicked.connect(self.move_player);vl.addWidget(move);vl.addStretch();self.editor.addTab(tools,'Player Tools')
        if self.roster.game=='06' and self.roster.tables['players.dbf'].has('SUPERSTAR'):self.editor.addTab(self.fss_page(),'Freestyle Superstar')
        elif self.roster.game in ('07','08') and self.roster.tables['players.dbf'].has('SSTAR_HF'):
            self.editor.addTab(self.fss07_page(),'Freestyle Superstar' if self.roster.game=='07' else 'FSS Fields')
        for i in range(self.editor.count()):
            if self.editor.tabText(i)==old:self.editor.setCurrentIndex(i);break
    def fss_page(self):
        page=W.QWidget();layout=W.QVBoxLayout(page);p=self.roster.tables['players.dbf'];row=self.current_player;info=calc.fss(p,row)
        enabled=W.QCheckBox('Enable FSS');enabled.setChecked(p.integer(row,'SUPERSTAR')!=0);layout.addWidget(enabled)
        combos=[]
        for title,bits in [('Offense',calc.OFF_BITS),('Defense',calc.DEF_BITS)]:
            box=W.QComboBox();box.addItem('None',0)
            for bit in bits:
                box.addItem(calc.NAMES[bit],bit);box.model().item(box.count()-1).setEnabled(bool(info['valid']&bit))
            active=next((b for b in bits if p.integer(row,'SUPERSTAR')&b),0);box.setCurrentIndex(box.findData(active));box.setEnabled(enabled.isChecked());layout.addWidget(W.QLabel(title));layout.addWidget(box);combos.append(box)
        scores=W.QTableWidget(8,3);scores.setHorizontalHeaderLabels(['Ability','Eligible','Score']);scores.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        for i,rule in enumerate(calc.DATA['fss_rules']):
            name,bit=rule[:2]
            for j,value in enumerate([name,'Yes' if info['valid']&bit else 'No',str(info['scores'][bit])]):scores.setItem(i,j,W.QTableWidgetItem(value))
        scores.horizontalHeader().setStretchLastSection(True);layout.addWidget(scores)
        def apply():
            snapshot=p.snapshot()
            try:
                mask=(combos[0].currentData()|combos[1].currentData()) if enabled.isChecked() else 0
                p.set(row,'VALIDSSTAR',info['valid']);p.set(row,'SUPERSTAR',mask)
                if mask:
                    values=calc.all_values('06',p,self.roster.tables.get('appearance.dbf'),row,self.roster.appearance_row(row),True,True)
                    if p.has('DUNKPACK') and 'DUNKPACK' in values:p.set(row,'DUNKPACK',values['DUNKPACK'])
                for box in combos:box.setEnabled(enabled.isChecked())
                self.after_edit('players.dbf',row,'SUPERSTAR')
            except Exception as e:p.restore(snapshot);self.error(e)
        enabled.toggled.connect(apply)
        for box in combos:box.currentIndexChanged.connect(apply)
        return page
    def fss07_page(self):
        page=W.QWidget();layout=W.QVBoxLayout(page);p=self.roster.tables['players.dbf'];row=self.current_player
        from . import fss_later
        try:limits=[str(rule[-1]) for rule in fss_later.rules(self.roster.game_dir)]
        except (ValueError,OSError):limits=['?']*8
        note=W.QLabel('The eight FSS categories use the stored eligibility bits for Superstar. A positive score otherwise gives Star. Cutoffs apply during recalculation. Temporary gameplay effects can change the base tier.')
        note.setWordWrap(True);layout.addWidget(note)
        status=W.QGroupBox('FSS status');status_form=W.QFormLayout(status)
        for label,field in [('Original designation','ISORIGSS'),('Valid abilities (raw)','VALIDSSTAR'),('Selected ability (raw)','SUPERSTAR')]:
            if p.has(field):status_form.addRow(label,self.field_widget(p,row,field,'players.dbf'))
        layout.addWidget(status)
        categories=[('High Flyer','HF'),('Playmaker','PM'),('Power','PW'),('Outside Scorer','SCO'),('Inside Scorer','SCI'),('Shooter','SH'),('Outside Stopper','STO'),('Inside Stopper','STI')]
        if p.has('VALIDSSTAR') and p.has('SUPERSTAR'):
            from .guided_fss import GuidedFss
            layout.insertWidget(1,GuidedFss(self,p,row,categories))
        grid=W.QGridLayout();grid.addWidget(W.QLabel('Category'),0,0);grid.addWidget(W.QLabel('Qualification score'),0,1);grid.addWidget(W.QLabel('Ability / animation selector'),0,2)
        grid.addWidget(W.QLabel('Base tier'),0,3)
        for i,(label,suffix) in enumerate(categories,1):
            tier=W.QLabel()
            tier.setObjectName('base_tier_'+suffix)
            grid.addWidget(tier,i,3)
            grid.addWidget(W.QLabel(label+' (cutoff '+limits[i-1]+')'),i,0)
            for column,field in [(1,'SSTAR_'+suffix),(2,'SS_'+suffix+'_ANI')]:
                grid.addWidget(self.field_widget(p,row,field,'players.dbf') if p.has(field) else W.QLabel('Not present'),i,column)
        group=W.QGroupBox('Eight FSS categories');group.setLayout(grid);layout.addWidget(group)
        if self.roster.game=='08':
            comparison=W.QLabel()
            comparison.setObjectName('original_defense_08')
            comparison.setWordWrap(True)
            layout.addWidget(comparison)
        self.refresh_fss_tiers(page,row)
        layout.addStretch()
        scroll=W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(page)
        return scroll
    def refresh_fss_tiers(self,page,row):
        from . import fss_later as fss
        p=self.roster.tables['players.dbf']
        from .guided_fss import GuidedFss
        guided=page.findChild(GuidedFss)
        if guided is not None:
            guided.refresh()
        for edit in page.findChildren(W.QLineEdit):
            field=edit.property('dbf_field')
            if field and (field in ('SUPERSTAR','VALIDSSTAR') or field.startswith('SSTAR_')) and not edit.hasFocus():
                edit.setText(p.value(row,field))
        mask=p.integer(row,'VALIDSSTAR',None)
        for suffix,bit in zip(fss.CATEGORIES,fss.BITS):
            label=page.findChild(W.QLabel,'base_tier_'+suffix)
            if label is not None:
                label.setText(fss.base_tier(mask,bit,p.integer(row,'SSTAR_'+suffix,None)))
        comparison=page.findChild(W.QLabel,'original_defense_08')
        if comparison is not None:
            scores=fss.original_defense_08(p,row)
            comparison.setText('08 original roster estimate at current ratings (read only)    '
                               f"Outside Stopper {scores.get('STO','?')}    Inside Stopper {scores.get('STI','?')}. "
                               'Recalculation uses the game tuning limits.')
    def choose_dunks(self):
        if not self.commit_pending() or self.current_player is None:return
        from .dunk_packages import Selection, load_packages
        from .dunk_dialog import DunkDialog
        try:
            if self.game.currentData()!=self.roster.game:
                raise ValueError('Select the matching game profile first.')
            store=self.asset_store()
            if store is None:
                self.choose_game_dir()
                store=self.asset_store()
                if store is None:return
            packages=load_packages(store.game_dir,self.lookup_names().catalog)
            selection=Selection(self.roster,self.current_player,packages)
            dialog=DunkDialog(selection,self)
            try:
                if dialog.exec() and selection.apply(dialog.values()):
                    self.after_edit('players.dbf',self.current_player,'Dunk packages')
                    self.build_player_editor()
            finally:
                dialog.deleteLater()
        except Exception as e:self.error(e)

    def run_auto(self,mode,force):
        if not self.commit_pending():return
        if self.current_player is None:return
        try:self.roster.apply_auto(self.current_player,mode,force);self.after_edit('players.dbf',self.current_player,'OVERALLRTG');self.build_player_editor()
        except Exception as e:self.error(e)
    def after_edit(self,key,row,field):
        if key=='players.dbf' and self.roster.game in ('07','08') and row==self.current_player:
            self.refresh_fss_tiers(self.editor,row)
        if self.navigation.currentIndex()==4 and key in ('players.dbf','appearance.dbf'):
            self.player_editor_dirty=True
        if key in ('shoesacc.dbf','headacc.dbf','sockacc.dbf','eyeacc.dbf'):
            self._name_resolver=None;self.refresh_lookup_controls()
        for model in self.findChildren(TableModel):
            if model.table is self.roster.tables.get(key):model.refresh_row(row)
        self.statusBar().showMessage(f'Unsaved changes — {key}: {field}');self.setWindowModified(True)
        self.update_diagnostics()
        if key=='appearance.dbf' or (key=='players.dbf' and field=='PLAYERPKG'):
            if self.roster.game=='05' and field in ('BODYTYPE','PLAYERPKG'):
                self.refresh_body05()
            for preview in self.editor.findChildren(PreviewWidget):preview.reload()
    def team_editor(self,row,tab='General'):
        tabs=W.QTabWidget();tabs.setObjectName('team_editor')
        definitions=[('General','teamGeneral'),('Ratings','teamRatings'),('Playbook','teamPlaybook'),('Venue / Flags','teamVenueFlags'),('GUI',None),('All Fields',None)]
        for title,key in definitions:
            page=W.QWidget();layout=W.QVBoxLayout(page);layout.setContentsMargins(0,0,0,0);tabs.addTab(page,title)
        def activate(index):
            page=tabs.widget(index);layout=page.layout()
            while layout.count():
                old=layout.takeAt(0).widget()
                if old is not None:old.hide();old.deleteLater()
            title,key=definitions[index]
            if title=='GUI':
                content=W.QScrollArea();content.setWidgetResizable(True);content.setWidget(self.team_previews(row))
            else:
                table=self.roster.tables['teams.dbf'];fields=FIELDS[key] if key else [(f.name,f.name) for f in table.fields];content=self.form('teams.dbf',row,fields)
            layout.addWidget(content)
        tabs.currentChanged.connect(activate)
        index=next((i for i,(title,key) in enumerate(definitions) if title==tab),0)
        if index:tabs.setCurrentIndex(index)
        else:activate(0)
        return tabs
    def coach_editor(self,row,tab='General'):
        table=self.roster.tables['coaches.dbf'];general=[]
        for label,field in FIELDS['coachGeneral']:
            if not table.has(field):field={'FNAME':'FIRSTNAME','NAME':'LASTNAME'}.get(field,field)
            general.append((label,field))
        appearance=[(label,field) for label,field in general if field in ('HEIGHT','WEIGHT','COLOR','BODYTYPE','EYECOLOR','EYEWEAR','SUIT','PLAYERPKG')]
        definitions=[('General',general),('Appearance',appearance),('All Fields',[(f.name,f.name) for f in table.fields])]
        tabs=W.QTabWidget();tabs.setObjectName('coach_editor')
        for title,fields in definitions:
            page=W.QWidget();layout=W.QVBoxLayout(page);layout.setContentsMargins(0,0,0,0);tabs.addTab(page,title)
        def activate(index):
            layout=tabs.widget(index).layout()
            while layout.count():
                widget=layout.takeAt(0).widget()
                if widget is not None:widget.hide();widget.deleteLater()
            layout.addWidget(self.form('coaches.dbf',row,definitions[index][1]))
        tabs.currentChanged.connect(activate);index=next((i for i,(title,fields) in enumerate(definitions) if title==tab),0)
        if index:tabs.setCurrentIndex(index)
        else:activate(0)
        return tabs
    def table_page(self,key,previews=True):
        page=W.QWidget();layout=W.QVBoxLayout(page)
        if key not in self.roster.tables:layout.addWidget(W.QLabel(f'{key} is not present in this roster.'));return page
        filters=W.QHBoxLayout();layout.addLayout(filters);search=W.QLineEdit();search.setPlaceholderText('Filter rows');filters.addWidget(search,1)
        if previews and key=='coaches.dbf':
            for label,callback in [('New Coach…',self.new_coach),('Duplicate Coach…',lambda:self.new_coach(True))]:
                button=W.QPushButton(label);button.setEnabled(not label.startswith('Duplicate') or bool(len(self.roster.tables[key])));button.clicked.connect(lambda checked=False,cb=callback:cb());filters.addWidget(button)
        if previews and key=='teamgear.dbf':
            button=W.QPushButton('Add Jersey…');button.clicked.connect(self.add_jersey);filters.addWidget(button)
        team=None
        if key=='teamgear.dbf' and previews:
            team=W.QComboBox();team.setObjectName('jersey_team_filter');team.addItem('All teams',None)
            for identity,name in sorted(self.roster.filter_teams(key).items(),key=lambda item:item[1]):team.addItem(f'{name} [{identity}]',identity)
            filters.addWidget(team)
        view=W.QTableView();view.setObjectName(key+'_view');model=TableModel(self.roster.tables[key],parent=view,label_getter=(lambda row:self.lookup_names().name(key,row)) if key in ('shoesacc.dbf','headacc.dbf','sockacc.dbf','eyeacc.dbf') else None);model.failed.connect(self.error);model.edited.connect(lambda row,field:self.after_edit(key,row,field))
        proxy=TeamRowFilter(view) if team is not None else QtCore.QSortFilterProxyModel(view);proxy.setSourceModel(model);proxy.setSortRole(QtCore.Qt.ItemDataRole.UserRole);proxy.setFilterKeyColumn(-1);proxy.setFilterCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive);view.setModel(proxy);view.setItemDelegate(ColorDelegate(view));view.setSortingEnabled(True)
        host=None
        if previews and key in ('teams.dbf','coaches.dbf','teamgear.dbf'):
            split=W.QSplitter();split.addWidget(view);host=W.QScrollArea();host.setWidgetResizable(True);split.addWidget(host);split.setSizes([700,600]);split.setStretchFactor(0,1);layout.addWidget(split)
            def selected(current,previous=QtCore.QModelIndex()):
                old=host.takeWidget();tab=old.tabText(old.currentIndex()) if isinstance(old,W.QTabWidget) else 'General'
                if old is not None:old.deleteLater()
                if not current.isValid():host.setWidget(W.QLabel('No rows match the current filters.'));return
                row=proxy.mapToSource(current).row();host.setWidget(self.team_editor(row,tab) if key=='teams.dbf' else self.coach_editor(row,tab) if key=='coaches.dbf' else self.jersey_previews(row))
            view.selectionModel().currentRowChanged.connect(selected)
            model.edited.connect(lambda row,field:selected(view.currentIndex()))
        else:layout.addWidget(view)
        def filter_rows():
            current=proxy.mapToSource(view.currentIndex());block=QtCore.QSignalBlocker(view.selectionModel())
            if team is not None:proxy.team=team.currentData()
            proxy.setFilterFixedString(search.text());proxy.invalidateFilter();index=proxy.mapFromSource(current)
            if not index.isValid() and proxy.rowCount():index=proxy.index(0,0)
            view.setCurrentIndex(index);del block
            if host is not None:selected(index)
        search.textChanged.connect(filter_rows)
        if team is not None:team.currentIndexChanged.connect(filter_rows)
        if model.rowCount():view.setCurrentIndex(proxy.index(0,0))
        return page
    def raw_page(self):
        page=W.QWidget();layout=W.QVBoxLayout(page);choice=W.QComboBox();choice.addItems(sorted(self.roster.tables));layout.addWidget(choice);stack=W.QStackedWidget();layout.addWidget(stack)
        # Lazy construction avoids filling every table at startup.
        holder={}
        def switch(key):
            if key not in holder:holder[key]=stack.addWidget(self.table_page(key,False))
            stack.setCurrentIndex(holder[key])
        choice.currentTextChanged.connect(switch)
        if choice.count():switch(choice.currentText())
        return page
    def new_player(self):
        if not self.commit_pending():return
        if not self.roster:return
        dialog=NewPlayerDialog(self.roster,self.current_player,self)
        if dialog.exec()!=W.QDialog.DialogCode.Accepted:return
        try:
            values,source=dialog.values();self.current_player=self.roster.create_player(values,source);self.rebuild();self.statusBar().showMessage('Player and matching appearance created. Save the roster when ready.');self.setWindowModified(True)
        except Exception as e:self.error(e)
    def refresh_player_actions(self):
        active=self.roster is not None and self.current_player is not None and self.roster.tables['players.dbf'].value(self.current_player,'DELETED')!='True'
        removed=self.roster is not None and any(self.roster.tables['players.dbf'].value(r,'DELETED')=='True' for r in range(len(self.roster.tables['players.dbf'])))
        for title,action in self.player_actions.items():action.setEnabled(self.roster is not None if title.startswith('Import') else removed if title.startswith('Restore') else active)
        for label,action in self.toolbar_actions.items():action.setEnabled(True if label=='Open Roster…' else self.roster is not None)
        for label,action in self.record_actions.items():
            available=self.roster is not None
            if available and 'Coach' in label:available='coaches.dbf' in self.roster.tables and (not label.startswith('Duplicate') or bool(len(self.roster.tables['coaches.dbf'])))
            if available and 'Jersey' in label:available='teamgear.dbf' in self.roster.tables and any(self.roster.tables['teamgear.dbf'].value(r,'DELETED')!='True' for r in range(len(self.roster.tables['teamgear.dbf'])))
            action.setEnabled(available)
    def desktop_menus(self):
        bar=self.menuBar();help_action=next(a for a in bar.actions() if a.text()=='Help')
        file=W.QMenu('File',self);edit=W.QMenu('Edit',self);tools=W.QMenu('Tools',self)
        for menu in (file,edit,tools):bar.insertMenu(help_action,menu)
        for label,key in [('Open Roster…',QtGui.QKeySequence.StandardKey.Open),('Save',QtGui.QKeySequence.StandardKey.Save),('Save As…',QtGui.QKeySequence.StandardKey.SaveAs)]:
            action=self.toolbar_actions[label];action.setShortcut(QtGui.QKeySequence(key));file.addAction(action)
        file.addSeparator();quit=file.addAction('Exit');quit.setShortcut(QtGui.QKeySequence(QtGui.QKeySequence.StandardKey.Quit));quit.triggered.connect(self.close)
        edit.addAction(self.toolbar_actions['New Player…'])
        for action in self.player_actions.values():edit.addAction(action)
        edit.addSeparator()
        for title,callback in [('New Coach…',self.new_coach),('Duplicate Coach…',lambda:self.new_coach(True)),('Add Jersey…',self.add_jersey)]:
            action=edit.addAction(title);action.triggered.connect(lambda checked=False,cb=callback:cb());self.record_actions[title]=action
        action=tools.addAction('Bulk Tools');action.triggered.connect(lambda:self.navigation.setCurrentIndex(8));self.record_actions['Bulk Tools']=action
        self.work_ethic_action=tools.addAction('Fix Live 06 WORKETHC…')
        self.work_ethic_action.setEnabled(self.game.currentData() == '06')
        self.work_ethic_action.triggered.connect(self.fix_work_ethic)
        self.logo_action=tools.addAction('Create Team Logo…');self.logo_action.triggered.connect(self.create_team_logo)
        for label in ('Changes','Validate','Game Folder…','Reload Names'):tools.addAction(self.toolbar_actions[label])
    def bulk_page(self):
        page=W.QWidget();layout=W.QVBoxLayout(page);layout.addWidget(W.QLabel('Bulk operations preview all field changes before applying. Removed records are excluded.'))
        for title,operation in BULK:
            verified=True
            button=W.QPushButton(title+'…');button.setEnabled(verified and (not operation.startswith('fss_') or self.roster.game!='05'));button.clicked.connect(lambda checked=False,op=operation:self.run_operation('bulk',operation=op));layout.addWidget(button)
        layout.addStretch();return page
    def selected_record(self,key,page):
        view=self.pages.widget(page).findChild(W.QTableView,key+'_view') if self.pages.count()>page else None
        return view.model().mapToSource(view.currentIndex()).row() if view is not None and view.currentIndex().isValid() else None
    def run_operation(self,kind,record=None,operation=None,duplicate=False):
        if self.roster is None or not self.commit_pending():return
        try:
            if kind=='coach' and 'coaches.dbf' not in self.roster.tables:raise DbfError('coaches.dbf is required')
            dialog=OperationDialog(self.roster,kind,self.current_player,record,self,operation,duplicate)
            if dialog.exec()!=W.QDialog.DialogCode.Accepted or dialog.plan is None or not dialog.plan.replacements:return
            result=self.roster.apply_operation(dialog.plan)
            if result and result[0]=='players.dbf':self.current_player=result[1]
            self.rebuild();self.setWindowModified(self.roster.dirty);self.statusBar().showMessage('Operation applied. Use Save / Save As to write the roster.')
            if result:
                key,row=result;page={'players.dbf':0,'coaches.dbf':2,'teamgear.dbf':3}[key];self.navigation.setCurrentIndex(page)
                if key!='players.dbf':
                    view=self.pages.widget(page).findChild(W.QTableView,key+'_view');proxy=view.model();view.setCurrentIndex(proxy.mapFromSource(proxy.sourceModel().index(row,0)))
        except Exception as e:self.error(e)
    def new_coach(self,duplicate=False):self.run_operation('coach',self.selected_record('coaches.dbf',2),duplicate=bool(duplicate))
    def add_jersey(self):self.run_operation('jersey',self.selected_record('teamgear.dbf',3))
    def restore_player(self):
        if self.roster and any(self.roster.tables['players.dbf'].value(r,'DELETED')=='True' for r in range(len(self.roster.tables['players.dbf']))):self.run_operation('restore')
        elif self.roster:self.error('No logically removed players are available to restore.')
    def apply_player_plan(self,plan):
        row=self.roster.apply_player_plan(plan)
        self.current_player=row if row is not None else next((i for i in range(len(self.roster.tables['players.dbf'])) if self.roster.tables['players.dbf'].value(i,'DELETED')!='True'),None)
        self.rebuild();self.setWindowModified(True);self.statusBar().showMessage('Player operation applied. Use Save / Save As to write the roster.')
    def duplicate_player(self):
        if not self.commit_pending() or self.current_player is None:return
        try:
            dialog=PlayerTransferDialog(self.roster,self.roster.export_player(self.current_player),True,self)
            if dialog.exec()==W.QDialog.DialogCode.Accepted and dialog.plan is not None:self.apply_player_plan(dialog.plan)
        except Exception as e:self.error(e)
    def export_player(self):
        if not self.commit_pending() or self.current_player is None:return
        try:
            package=self.roster.export_player(self.current_player)
            filename,_=W.QFileDialog.getSaveFileName(self,'Export Player Package',f"player_{package['player']['PLAYERID']}.json",'Player Package (*.json)')
            if not filename:return
            target=Path(filename)
            if any(t.path and target.resolve()==t.path.resolve() for t in self.roster.tables.values()):raise ValueError('Choose a JSON filename separate from the roster DBFs')
            atomic_write(target,(json.dumps(package,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));self.statusBar().showMessage('Player package exported.')
        except Exception as e:self.error(e)
    def import_player(self):
        if not self.commit_pending() or self.roster is None:return
        filename,_=W.QFileDialog.getOpenFileName(self,'Import Player Package','','Player Package (*.json)')
        if not filename:return
        try:
            with Path(filename).open('rb') as source:data=source.read(8*1024*1024+1)
            if len(data)>8*1024*1024:raise ValueError('Player package exceeds the 8 MiB limit')
            package=json.loads(data.decode('utf-8-sig'));self.roster.check_package(package);dialog=PlayerTransferDialog(self.roster,package,False,self)
            if dialog.exec()==W.QDialog.DialogCode.Accepted and dialog.plan is not None:self.apply_player_plan(dialog.plan)
        except Exception as e:self.error(e)
    def remove_player(self):
        if not self.commit_pending() or self.current_player is None:return
        try:
            plan=self.roster.prepare_player_removal(self.current_player)
            if W.QMessageBox.question(self,'Remove Player',plan.description,W.QMessageBox.StandardButton.Yes|W.QMessageBox.StandardButton.No,W.QMessageBox.StandardButton.No)==W.QMessageBox.StandardButton.Yes:self.apply_player_plan(plan)
        except Exception as e:self.error(e)
    def move_player(self):
        if not self.commit_pending():return
        if self.current_player is None:return
        teams=self.roster.team_names();items=[f'{name} [{i}]' for i,name in sorted(teams.items(),key=lambda v:v[1])];ids=[i for i,name in sorted(teams.items(),key=lambda v:v[1])]
        selected,ok=W.QInputDialog.getItem(self,'Move Player','Destination',items,editable=False)
        if not ok:return
        try:self.roster.move_player(self.current_player,ids[items.index(selected)]);self.rebuild();self.setWindowModified(True)
        except Exception as e:self.error(e)
    def fix_work_ethic(self):
        if self.game.currentData() != '06':
            return
        from . import work_ethic
        from .tuning_browser import inspect_bin
        title = 'Fix Live 06 WORKETHC'
        store = self.asset_store()
        start = str(store.game_dir / 'offseasn.bin') if store else ''
        filename, _ = W.QFileDialog.getOpenFileName(self, title, start, 'Live 06 (offseasn.bin)')
        if not filename:
            return
        path = Path(filename)
        try:
            original = work_ethic.preview(path)
            if original is None:
                W.QMessageBox.information(self, title, 'The Live 07/08 thresholds are already installed.')
                return
            rows = []
            for i in range(0, 15, 5):
                before = ' '.join(map(str, work_ethic.ORIGINAL[i:i+5]))
                after = ' '.join(map(str, work_ethic.FIXED[i:i+5]))
                group = i // 5 * 3
                rows.append(f'DESTINY {group}–{group+2}    {before}  →  {after}')
            message = (f'{path}\n\nReplace rookie work ethic thresholds with the Live 07/08 values?\n\n'
                       + '\n'.join(rows) + '\n\nStudio will verify a new .bak copy beside the file first. '
                       'This applies immediately, independently of roster saves. Existing players keep their values.')
            buttons = W.QMessageBox.StandardButton
            if W.QMessageBox.question(self, title, message, buttons.Yes | buttons.Cancel, buttons.Cancel) != buttons.Yes:
                return
            backup = work_ethic.apply_repair(path, original)
        except (OSError, ValueError) as exc:
            self.error(exc)
            return
        status = f'WORKETHC thresholds updated and verified.\n\nBackup saved to {backup}'
        browser = getattr(self, 'bin_browser', None)
        if self.roster and browser and browser.folder == path.parent.resolve():
            try:
                browser.files[path.name] = inspect_bin(path, '06')
                if browser.names.currentText() == path.name:
                    browser.select(path.name)
            except OSError:
                status += '\nReload the tuning folder to refresh the preview.'
        W.QMessageBox.information(self, title, status)

    def diagnostics_page(self):
        from .tuning_browser import BinBrowser
        page=W.QWidget();layout=W.QVBoxLayout(page);buttons=W.QHBoxLayout();layout.addLayout(buttons)
        supported=self.roster.game in ('05','06','07','08')
        for label,kind in [('Load tuning folder…','folder'),('Load tradeval.bin…','trade'),('Load cashdata.bin…','cash')]:
            button=W.QPushButton(label);button.setEnabled(supported and (kind!='trade' or self.roster.game!='05'));button.clicked.connect(lambda checked=False,k=kind:self.load_tuning(k));buttons.addWidget(button)
        buttons.addWidget(W.QLabel('Valuation date'))
        self.valuation=W.QDateEdit(QtCore.QDate(1999+int(self.roster.game),10,1));self.valuation.setCalendarPopup(True);self.valuation.setDisplayFormat('yyyy-MM-dd');buttons.addWidget(self.valuation)
        self.valuation.setEnabled(supported)
        tabs=W.QTabWidget()
        layout.addWidget(tabs)
        self.diagnostics=W.QPlainTextEdit()
        self.diagnostics.setReadOnly(True)
        self.contract_draws=None
        self.sample_contract=W.QPushButton('Generate contract sample')
        self.sample_contract.clicked.connect(self.draw_contract)
        buttons.addWidget(self.sample_contract)
        tabs.addTab(self.diagnostics,'Player')
        self.bin_browser=BinBrowser()
        tabs.addTab(self.bin_browser,'Tuning files')
        tabs.setTabEnabled(1,supported)
        self.valuation.dateChanged.connect(self.update_diagnostics)
        self.update_diagnostics()
        return page
    def load_tuning(self,kind):
        game=self.roster.game
        store=self.asset_store()
        start=str(tuning.tuning_folder(store.game_dir,game)) if store else ''
        try:
            if kind=='folder':
                folder=W.QFileDialog.getExistingDirectory(self,f'Live {game} tuning folder',start)
                if not folder:return
                decoded=self.bin_browser.load(folder,game)
                self.trade_data=decoded.get('tradeval.bin')
                self.cash_data=decoded.get('cashdata.bin')
                self.statusBar().showMessage(f'{len(decoded)} files loaded. See Tuning files for details.')
            else:
                filename,_=W.QFileDialog.getOpenFileName(self,f'Load Live {game} tuning',start,'BIN files (*.bin)')
                if not filename:return
                if kind=='trade':self.trade_data=tuning.decode_trade(Path(filename),game)
                else:self.cash_data=tuning.decode_cash(Path(filename),game)
            self.update_diagnostics()
        except Exception as e:self.error(e)
    def draw_contract(self):
        import random
        self.contract_draws=[random.randrange(100) for _ in range(2)]+[random.randrange(5) for _ in range(7)]
        self.update_diagnostics()
        self.diagnostics.find('CONTRACT EXPECTATION')

    def update_diagnostics(self):
        if not hasattr(self,'diagnostics') or not self.roster:return
        self.sample_contract.setEnabled(self.cash_data is not None and self.current_player is not None)
        self.diagnostics.setPlainText(describe(self.roster,self.current_player,self.trade_data,self.cash_data,self.valuation.date().toPyDate(),self.contract_draws))

    def lookup_names(self):
        asset=self.asset_store();root=asset.game_dir if asset is not None else None;key=(id(self.roster),self.game.currentData(),str(root))
        if key!=self._name_key:
            self._catalog=LocalizationCatalog(root);self._name_key=key;self._name_resolver=None
        if self._name_resolver is None:self._name_resolver=LookupNames(self.roster,self._catalog)
        return self._name_resolver
    def refresh_lookup_controls(self):
        if not self.roster:return
        names=self.lookup_names()
        for box in self.findChildren(W.QComboBox):
            key=box.property('lookup_table')
            if not key or key not in self.roster.tables:continue
            current=box.currentData();table=self.roster.tables[key];block=QtCore.QSignalBlocker(box);box.clear()
            for i in range(len(table)):
                if table.value(i,'DELETED')!='True':box.addItem(f"{names.name(key,i)} [{table.integer(i,'ID')}]",table.integer(i,'ID'))
            index=box.findData(current)
            if index<0:box.insertItem(0,f'Unknown [{current}]',current);index=0
            box.setCurrentIndex(index);del block
        for model in self.findChildren(TableModel):
            if model.label_getter and model.rowCount():model.dataChanged.emit(model.index(0,0),model.index(model.rowCount()-1,model.columnCount()-1))
    def reload_lookup_names(self):
        if not self.roster:return
        self._name_key=None;self.refresh_lookup_controls();catalog=self.lookup_names().catalog
        self.statusBar().showMessage(('Loaded lookup names: '+', '.join(Path(p).name for p in catalog.sources)) if catalog.sources else 'No usable loc/locale.eng or loc/gameloc.eng; unresolved names show IDs.' )
        if catalog.errors:self.statusBar().showMessage('Lookup name errors: '+'; '.join(catalog.errors))
    def sync_game_dir(self):
        if self.roster is None:return
        override=self.asset_store_override
        self.roster.game_dir=(override.game_dir if override is not None else
                              self.settings.value(f'game_dirs/{self.roster.game}','') or None)
    def asset_store(self):
        if self.asset_store_override is not None:return self.asset_store_override
        game=self.game.currentData();directory=self.settings.value(f'game_dirs/{game}','')
        if not directory or not Path(directory).is_dir():return None
        if game not in self.asset_stores or self.asset_stores[game].game_dir!=Path(directory).resolve():self.asset_stores[game]=AssetStore(directory)
        return self.asset_stores[game]
    def choose_game_dir(self):
        game=self.game.currentData();directory=W.QFileDialog.getExistingDirectory(self,'Choose NBA Live Game Folder',self.settings.value(f'game_dirs/{game}',''))
        if not directory:return
        self.settings.setValue(f'game_dirs/{game}',directory);self.sync_game_dir();self.asset_stores.pop(game,None);self._name_key=None;self.refresh_lookup_controls()
        for preview in self.findChildren(PreviewWidget):preview.reload()
        if self.roster and self.roster.game=='05':self.update_diagnostics()
        if self.roster and self.roster.game=='05':self.refresh_body05()
        self.statusBar().showMessage(f'Game assets: {directory}')
    def portrait_spec(self,row):
        package=self.roster.tables['players.dbf'].value(row,'PLAYERPKG').strip()
        if not package:raise ValueError('Assign a Player Package to load the portrait.')
        return Spec(f'plyrprts~{package}.big','plyrprts.viv',True)
    def accessory_spec(self,row,field):
        appearance=self.roster.tables['appearance.dbf'];identity=appearance.integer(row,field)
        key={'EYEWEAR':'eyeacc.dbf','HEADWEAR':'headacc.dbf','SOCKS':'sockacc.dbf','HOMESHOE':'shoesacc.dbf','AWAYSHOE':'shoesacc.dbf'}[field]
        lookup=self.roster.tables.get(key)
        if lookup is None:raise ValueError(f'{key} is not available.')
        match=next((r for r in range(len(lookup)) if lookup.integer(r,'ID')==identity),None)
        stem=lookup.value(match,'TEXNAME').strip() if match is not None else ''
        # Sock TEXNAME names the in-game texture (e.g. r001), not its UI icon.
        if field=='SOCKS' and identity>=0:stem=f'so{identity:02d}'
        if not stem:raise ValueError('No preview texture is assigned to this accessory.')
        return Spec(f'misc~creaicns~{stem}.big','misc.viv')
    def best_player(self,team):
        players=self.roster.tables['players.dbf'];rows=[i for i in range(len(players)) if players.integer(i,'TEAM')==team and players.value(i,'DELETED')!='True']
        return max(rows,key=lambda i:(players.integer(i,'OVERALLRTG'),-players.integer(i,'PLAYERID')),default=None)
    def team_code(self,team,field):
        teams=self.roster.tables.get('teams.dbf')
        if teams is None:return ''
        row=next((r for r in range(len(teams)) if teams.integer(r,'TEAMNUM')==team),None)
        return teams.value(row,field).strip().lower() if row is not None else ''
    def create_team_logo(self,checked=False,code=None):
        from .logo_dialog import LogoCreatorDialog
        try:
            LogoCreatorDialog(self,code).exec()
        except Exception as e:self.error(e)
    def team_previews(self,row):
        team=self.roster.tables['teams.dbf'];code=team.value(row,'TEAMABR2').strip().lower();page=W.QWidget();layout=W.QGridLayout(page);layout.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        if not code:layout.addWidget(W.QLabel('TEAMABR2 is needed to locate team UI assets.'),0,0);return page
        create=W.QPushButton('Create Team Logo…');create.clicked.connect(lambda checked=False,c=code:self.create_team_logo(code=c));layout.addWidget(create,0,0,1,2)
        variants=[('Large – Left',f'logos~large~{code}_l.big'),('Large – Right',f'logos~large~{code}_r.big')] if self.roster.game=='05' else [('Jersey Select',f'logos~large~{code}_jsel.big'),('Large',f'logos~large~{code}_l.big'),('Pause',f'logos~pause~{code}.big'),('PDA',f'logos~PDA~{code}_pda.big')]
        variants += [('Medium',f'logos~medium~{code}.big'),('Overlay',f'logos~overlays~{code}.big'),('Portrait Large',f'logos~port_lrg~{code}.big'),('Wordmark',f'logos~wordmark~{code}.big'),('Schedule',f'schedule~sched_{code}.big')]
        if self.roster.game in ('07','08'):
            variants.extend([('Portrait Large (P)',f'logos~port_lrg~{code}_p.big'),
                             ('Road Trip',f'logos~roadtrip~{code}.big'),
                             ('Score',f'logos~score~{code}_s.big')])
            if self.roster.game=='07':
                variants=[v for v in variants if v[0] not in ('Pause','Jersey Select','Overlay')]
            if self.roster.game=='08':variants.append(('Team Logos',f'logos~teamlogos~{code}.big'))
        for i,(title,name) in enumerate(variants):
            spec=Spec(name,'schedule.viv' if title=='Schedule' else 'logos.viv');layout.addWidget(PreviewWidget(title,lambda s=spec:s,self.asset_store,self.choose_game_dir,page),1+i//2,i%2)
        return page
    def jersey_previews(self,row):
        gear=self.roster.tables['teamgear.dbf'];team=gear.integer(row,'TEAM');code=self.team_code(team,'TEAMABR2');uniform=self.team_code(team,'TEAMABR4');shape=gear.value(row,'SHPNAME').strip().lower();page=W.QWidget();layout=W.QVBoxLayout(page)
        details=[('Jersey Type','JERSEYTYPE'),('Neck Type','NECKTYPE'),('Name Type','NAMETYPE'),('Default Shoe','SHOE')]
        if any(gear.has(field) for label,field in details):
            group=W.QGroupBox('Jersey Details');form=W.QFormLayout(group)
            for label,field in details:
                if gear.has(field):form.addRow(label,self.field_widget(gear,row,field,'teamgear.dbf'))
            layout.addWidget(group)
        colour_fields=[f.name for f in gear.fields if is_rgb(gear,f.name)]
        if colour_fields:
            colours=W.QGroupBox('Uniform Colors');form=W.QFormLayout(colours)
            for field in colour_fields:form.addRow(field,self.field_widget(gear,row,field,'teamgear.dbf'))
            layout.addWidget(colours)
        if not code or not uniform or not shape:layout.addWidget(W.QLabel('TEAMABR2, TEAMABR4 and SHPNAME are needed for jersey previews.'));return page
        player_label=W.QLabel();layout.addWidget(player_label)
        def portrait_spec():
            best=self.best_player(team);players=self.roster.tables['players.dbf'];number=players.value(best,'NUMBER').strip() if best is not None else None
            player_label.setText(f"Best player: {players.value(best,'FNAME')} {players.value(best,'NAME')} · #{number}" if best is not None else 'No player assigned to this team.')
            return Spec(f'jerseys~{code}~{code}_{shape}.big','jerseys.viv',number=number)
        base=(uniform+shape).replace(' ','');texture=Spec(base+'.fsh',base+'.viv',texture='buni',uniform=True)
        layout.addWidget(PreviewWidget('Jersey Portrait',portrait_spec,self.asset_store,self.choose_game_dir,page));layout.addWidget(PreviewWidget('Uniform BUNI Texture',lambda:texture,self.asset_store,self.choose_game_dir,page));layout.addStretch();return page
    def show_changes(self):
        if not self.roster:return
        dialog=W.QDialog(self);dialog.setWindowTitle('Unsaved Changes');dialog.resize(850,600);layout=W.QVBoxLayout(dialog);text=W.QPlainTextEdit();text.setReadOnly(True);text.setPlainText('\n'.join(c for t in self.roster.tables.values() for c in t.changes()) or 'No changes.');layout.addWidget(text);button=W.QPushButton('Close');button.clicked.connect(dialog.accept);layout.addWidget(button);dialog.exec()
    def validate(self):
        if not self.roster or not self.commit_pending():return
        issues=self.roster.validate()
        if not issues:
            W.QMessageBox.information(self,'Roster Validation','No relationship issues found by the current validator.')
            return
        from collections import Counter
        import re
        counts=Counter(re.sub(r' row \d+(?=:)', '', item) for item in issues)
        dialog=W.QDialog(self);dialog.setWindowTitle('Roster Validation');dialog.resize(750,520)
        layout=W.QVBoxLayout(dialog)
        layout.addWidget(W.QLabel(f'{len(issues)} findings in the current roster. Validation leaves the data unchanged.'))
        tabs=W.QTabWidget();layout.addWidget(tabs)
        for title,lines in [('Summary',[f'{count} × {label}' for label,count in counts.most_common()]),('All rows',issues)]:
            view=W.QPlainTextEdit();view.setReadOnly(True);view.setPlainText('\n'.join(lines));tabs.addTab(view,title)
        close=W.QPushButton('Close');close.clicked.connect(dialog.accept);layout.addWidget(close);dialog.exec()
    def save(self,save_as=False):
        if not self.commit_pending():return
        if not self.roster:return
        target=W.QFileDialog.getExistingDirectory(self,'Save roster as') if save_as else None
        if save_as and not target:return
        try:
            backup=self.roster.save(target);self.setWindowModified(False);self.statusBar().showMessage('Roster saved.'+(f' Backup: {backup}' if backup else ''))
        except Exception as e:self.error(e)
    def closeEvent(self,event):
        if self.confirm_discard():event.accept()
        else:event.ignore()


def main():
    import sys
    app=W.QApplication(sys.argv);app.setApplicationName('NBA Live Creation Studio');app.setOrganizationName('NBA Live Creation Studio')
    window=MainWindow();window.show();sys.exit(app.exec())
