# SPDX-License-Identifier: GPL-3.0-only
"""Run separately: Qt native crashes cannot be caught by unittest assertions."""
import os,sys,tempfile,faulthandler,time
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
faulthandler.enable()
from pathlib import Path
from PyQt6 import QtCore,QtWidgets as W
from nba_live_studio.ui import MainWindow
from nba_live_studio.assets import AssetStore
from fixtures import roster_fixture
from asset_fixtures import scene

app=W.QApplication([]);app.setQuitOnLastWindowClosed(False)
def unhandled(kind,value,tb):
    import traceback
    traceback.print_exception(kind,value,tb);os._exit(9)
sys.excepthook=unhandled
with tempfile.TemporaryDirectory() as d:
    root=Path(d);folder=roster_fixture(root/'roster');game=root/'game';(game/'faces').mkdir(parents=True);(game/'faces/plyrprts~TEST.big').write_bytes(scene())
    main=MainWindow();main.error=lambda e:unhandled(type(e),e,None);main.load_folder(folder)
    # Keep asynchronous jobs pending while the tabs and editors are destroyed/rebuilt.
    class SlowAssets(AssetStore):
        def render(self,*args,**kwargs):time.sleep(.002);return super().render(*args,**kwargs)
    main.asset_store_override=SlowAssets(game);p=main.roster.tables['players.dbf'];p.set(0,'ROSTERPOS',0);p.set(0,'PLAYERPKG','TEST')
    p.append(dict(PLAYERID=2,FNAME='Bench',NAME='Player',TEAM=0,ROSTERPOS=5,PLAYERPKG='TEST'))
    main.roster.tables['appearance.dbf'].append(dict(APPEARID=2))
    main.rebuild();main.show();changes=[]
    main.player_model.layoutChanged.connect(lambda:changes.append('layout'))
    for i in range(12):
        main.navigation.setCurrentIndex(7);app.processEvents();main.manager.table.selectRow(main.manager.rows.index(1));main.manager.assign(i%2)
        app.sendPostedEvents(None,QtCore.QEvent.Type.DeferredDelete)
        if i%2:main.navigation.setCurrentIndex(1);app.processEvents()
        main.navigation.setCurrentIndex(0);app.processEvents()
        main.editor.setCurrentIndex(i%main.editor.count());app.processEvents();main.player_table.setCurrentIndex(main.player_proxy.index(i%2,0));app.processEvents()
        if i in (3,7):
            plan=main.roster.prepare_player_duplicate(0,50) if i==3 else main.roster.prepare_player_import(main.roster.export_player(0),50)
            main.apply_player_plan(plan);main.player_model.layoutChanged.connect(lambda:changes.append('layout'))
        if i==9:
            main.roster.apply_operation(main.roster.prepare_bulk('overall'));main.roster_changed()
            manager=main.manager;manager.team.setCurrentIndex(manager.team.findData(0));manager.drop_player(manager.drag_mime(1),i%2)
        assert p.integer(1,'ROSTERPOS')==i%2
        assert main.player_proxy.mapToSource(main.player_table.currentIndex()).isValid()
    assert not changes,'Value edits must not emit a structural layout change'
    QtCore.QThreadPool.globalInstance().waitForDone(10000);app.processEvents()
    main.confirm_discard=lambda:True;main.close();main.deleteLater();app.sendPostedEvents(None,QtCore.QEvent.Type.DeferredDelete)
print('ROSTER_SWITCH_OK',flush=True)
