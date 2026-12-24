# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass
from pathlib import Path
from PyQt6 import QtCore,QtGui,QtWidgets as W
from . import ea
from .assets import AssetRef,Archive,atomic_write


@dataclass(frozen=True)
class Spec:
    name:str
    viv:str|None=None
    portrait:bool=False
    texture:str|None=None
    uniform:bool=False
    number:str|None=None


def qimage(rgba):
    h,w=rgba.shape[:2];return QtGui.QImage(rgba.tobytes(),w,h,w*4,QtGui.QImage.Format.Format_RGBA8888).copy()


class PreviewSurface(W.QWidget):
    def __init__(self,size=180,portrait=False,parent=None):
        super().__init__(parent);self.setFixedSize(size+2,size+2);self.image=None;self.portrait=portrait;self.message='No preview';self.checkerboard=True
    def set_result(self,image=None,message=''):
        self.image=image;self.message=message;self.update()
    def paintEvent(self,event):
        painter=QtGui.QPainter(self)
        if self.checkerboard:
            painter.fillRect(self.rect(),QtGui.QColor('#eeeeee'))
            for y in range(1,self.height()-1,8):
                for x in range(1,self.width()-1,8):
                    if ((x-1)//8+(y-1)//8)%2:painter.fillRect(x,y,8,8,QtGui.QColor('#d1d5d8'))
            painter.setPen(QtGui.QColor('#8b969f'));painter.drawRect(self.rect().adjusted(0,0,-1,-1))
        if self.image is not None:
            image=self.image
            if self.portrait:painter.drawImage(1,1,image)
            else:
                fitted=image.scaled(self.size()-QtCore.QSize(10,10),QtCore.Qt.AspectRatioMode.KeepAspectRatio,QtCore.Qt.TransformationMode.SmoothTransformation)
                painter.drawImage((self.width()-fitted.width())//2,(self.height()-fitted.height())//2,fitted)
        else:
            painter.setPen(QtGui.QColor('#33434f'));painter.drawText(self.rect().adjusted(5,5,-5,-5),QtCore.Qt.AlignmentFlag.AlignCenter|QtCore.Qt.TextFlag.TextWordWrap,self.message)
        painter.end()


class Signals(QtCore.QObject):done=QtCore.pyqtSignal(int,object,object,str)


class LoadJob(QtCore.QRunnable):
    def __init__(self,ticket,store,spec,frame,ref=None):
        super().__init__();self.ticket=ticket;self.store=store;self.spec=spec;self.frame=frame;self.ref=ref;self.signals=Signals()
    def run(self):
        try:
            ref=self.ref or self.store.resolve(self.spec.name,self.spec.viv,self.spec.uniform)
            result=self.store.render(ref,self.spec.portrait,self.frame,self.spec.texture,self.spec.number);self.signals.done.emit(self.ticket,ref,(qimage(result.rgba),result.detail),'')
        except Exception as e:self.signals.done.emit(self.ticket,None,None,str(e))


class PreviewWidget(W.QGroupBox):
    updated=QtCore.pyqtSignal()
    def __init__(self,title,spec,store_getter,choose_game,parent=None,compact=False,fixed_ref=None,install_store_getter=None):
        super().__init__(title,parent);self.spec_getter=spec;self.store_getter=store_getter;self.install_store_getter=install_store_getter or store_getter;self.choose_game=choose_game;self.fixed_ref=fixed_ref;self.ref=None;self.image=None;self.ticket=0;self.jobs={}
        self.setMaximumWidth(300 if not compact else 230);layout=W.QVBoxLayout(self)
        try:portrait=bool(spec().portrait)
        except Exception:portrait=False
        self.surface=PreviewSurface(128 if portrait else 64 if compact else 180,portrait,self);layout.addWidget(self.surface,0,QtCore.Qt.AlignmentFlag.AlignHCenter)
        self.detail=W.QLabel();self.detail.setWordWrap(True);self.detail.setMinimumHeight(56 if compact else 90);self.detail.setMinimumWidth(0);self.detail.setTextFormat(QtCore.Qt.TextFormat.PlainText);self.detail.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse);layout.addWidget(self.detail)
        row=W.QHBoxLayout();layout.addLayout(row);self.frame=W.QSpinBox();self.frame.setRange(0,9999);self.frame.setPrefix('Frame ');self.frame.setToolTip('Preview frame; 0 is the default');self.frame.valueChanged.connect(self.reload);row.addWidget(self.frame)
        menu=W.QMenu(self)
        for title,callback in [('Reload',self.reload),('Export Asset…',self.export),('Export PNG…',self.export_png),('Import / Replace…',self.install),('Create Loose Override',self.override)]:menu.addAction(title,callback)
        manage=W.QToolButton();manage.setText('Asset');manage.setMenu(menu);manage.setPopupMode(W.QToolButton.ToolButtonPopupMode.InstantPopup);row.addWidget(manage);layout.addStretch()
        self.reload()
    def reload(self):
        self.ticket+=1;ticket=self.ticket;self.ref=None;self.image=None;self.surface.set_result(message='Loading…')
        try:
            spec=self.spec_getter();store=self.store_getter()
            if store is None:self.surface.set_result(message='Set game folder');self.detail.setText('Choose Game Folder in the toolbar.');return
            self.detail.setText(spec.name)
            job=LoadJob(ticket,store,spec,self.frame.value(),self.fixed_ref);self.jobs[ticket]=job;job.signals.done.connect(self.loaded);QtCore.QThreadPool.globalInstance().start(job)
        except Exception as e:self.surface.set_result(message='No preview');self.detail.setText(str(e))
    @QtCore.pyqtSlot(int,object,object,str)
    def loaded(self,ticket,ref,result,error):
        self.jobs.pop(ticket,None)
        if ticket!=self.ticket:return
        if error:self.surface.set_result(message='Preview unavailable');self.detail.setText(error);self.updated.emit();return
        self.ref=ref;self.image,detail=result;self.surface.set_result(self.image);self.detail.setText(f'{ref.origin}\n{detail}');self.setToolTip(ref.name);self.updated.emit()
    def _store(self):
        store=self.install_store_getter()
        if store is None:self.choose_game();store=self.install_store_getter()
        if store is None:raise ea.AssetError('Choose a game folder first.')
        return store
    def _error(self,error):W.QMessageBox.warning(self,'Asset',str(error))
    def export(self):
        try:
            spec=self.spec_getter();ref=self.ref or self.fixed_ref
            if ref is None:ref=self._store().resolve(spec.name,spec.viv,spec.uniform)
            path,_=W.QFileDialog.getSaveFileName(self,'Export Asset',spec.name)
            if path:
                if ref.entry is not None and Path(path).resolve()==ref.path.resolve():raise ea.AssetError('Choose an export path different from the source archive.')
                atomic_write(path,ref.path.read_bytes() if ref.entry is None else ref.read())
        except Exception as e:self._error(e)
    def export_png(self):
        if self.image is None:return
        path,_=W.QFileDialog.getSaveFileName(self,'Export Preview PNG',self.spec_getter().name.rsplit('.',1)[0]+'.png','PNG (*.png)')
        if path and not self.image.save(path,'PNG'):self._error('Could not save the PNG.')
    def install(self):
        try:
            spec=self.spec_getter();store=self._store();path,_=W.QFileDialog.getOpenFileName(self,'Import / Replace Asset',filter='EA assets (*.big *.fsh)')
            if not path:return
            if Path(path).stat().st_size>ea.LIMIT:raise ea.AssetError('Import file exceeds the supported asset size.')
            data=Path(path).read_bytes();target,backup=store.install(spec.name,data,spec.viv,spec.uniform)
            self.fixed_ref=None;self.reload()
            if hasattr(self.window(),'statusBar'):self.window().statusBar().showMessage(f'Installed: {target}'+(f' · Backup: {backup}' if backup else ''),10000)
        except Exception as e:self._error(e)
    def override(self):
        try:
            spec=self.spec_getter();store=self._store();ref=self.ref or self.fixed_ref or store.resolve(spec.name,spec.viv,spec.uniform);store.create_override(ref,spec.viv,spec.uniform);self.fixed_ref=None;self.reload()
        except Exception as e:self._error(e)


class AssetBrowser(W.QWidget):
    def __init__(self,store_getter,choose_game,parent=None):
        super().__init__(parent);self.store_getter=store_getter;self.choose_game=choose_game;self.archive=None;self.current_preview=None
        layout=W.QVBoxLayout(self);row=W.QHBoxLayout();layout.addLayout(row)
        for text,callback in [('Open BIG / FSH…',self.open_file),('Browse VIV / BIG…',self.browse_archive),('Extract Archive…',self.extract)]:
            button=W.QPushButton(text);button.clicked.connect(callback);row.addWidget(button)
        note=W.QLabel('Asset imports and loose overrides are written immediately with backups. Original VIV archives are not modified.');note.setWordWrap(True);layout.addWidget(note)
        split=W.QSplitter();layout.addWidget(split,1);left=W.QWidget();vl=W.QVBoxLayout(left);self.search=W.QLineEdit();self.search.setPlaceholderText('Filter archive entries');vl.addWidget(self.search);self.entries=W.QListWidget();vl.addWidget(self.entries);split.addWidget(left)
        self.right=W.QWidget();self.right_layout=W.QVBoxLayout(self.right);split.addWidget(self.right);split.setStretchFactor(1,1)
        self.search.textChanged.connect(self.filter_entries);self.entries.currentItemChanged.connect(self.select_entry)
    def filter_entries(self,text):
        for i in range(self.entries.count()):self.entries.item(i).setHidden(text.casefold() not in self.entries.item(i).text().casefold())
    def _show(self,ref):
        while self.right_layout.count():
            item=self.right_layout.takeAt(0)
            if item.widget():item.widget().deleteLater()
        portrait=ref.name.casefold().startswith('plyrprts~');spec=Spec(Path(ref.name.replace('\\','/')).name,portrait=portrait)
        # Manual preview does not need a configured game folder. Installing still does.
        from .assets import AssetStore
        fallback=AssetStore(ref.path.parent)
        getter=lambda:self.store_getter() or fallback
        self.current_preview=PreviewWidget('Asset Preview',lambda:spec,getter,self.choose_game,self,fixed_ref=ref,install_store_getter=self.store_getter);self.right_layout.addWidget(self.current_preview,0,QtCore.Qt.AlignmentFlag.AlignTop)
    def open_file(self):
        path,_=W.QFileDialog.getOpenFileName(self,'Open UI Asset',filter='EA UI assets (*.big *.fsh)')
        if path:self._show(AssetRef(Path(path).name,str(path),Path(path)))
    def browse_archive(self):
        path,_=W.QFileDialog.getOpenFileName(self,'Browse EA Archive',filter='EA archives (*.viv *.big)')
        if not path:return
        try:
            self.archive=Archive(path);self.entries.clear()
            for entry in self.archive.entries:self.entries.addItem(entry.name)
            self.filter_entries(self.search.text())
        except Exception as e:W.QMessageBox.warning(self,'Archive',str(e))
    def select_entry(self,current,previous):
        if current and self.archive:self._show(AssetRef(Path(current.text().replace('\\','/')).name,f'{self.archive.path.name} → {current.text()}',self.archive.path,current.text()))
    def extract(self):
        if self.archive is None:return
        folder=W.QFileDialog.getExistingDirectory(self,'Extract Archive To')
        if not folder:return
        try:
            paths=self.archive.extract_all(folder);W.QMessageBox.information(self,'Extracted',f'Extracted {len(paths)} entries.')
        except Exception as e:W.QMessageBox.warning(self,'Extraction failed',str(e))
