# SPDX-License-Identifier: GPL-3.0-only
"""Small original navigation icons drawn with Qt; no external font dependency."""
from PyQt6 import QtCore,QtGui


def icon(kind):
    pm=QtGui.QPixmap(40,40);pm.fill(QtCore.Qt.GlobalColor.transparent);p=QtGui.QPainter(pm);p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    color=QtGui.QColor('#247eb0');p.setPen(QtGui.QPen(color,2.4,QtCore.Qt.PenStyle.SolidLine,QtCore.Qt.PenCapStyle.RoundCap,QtCore.Qt.PenJoinStyle.RoundJoin));p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
    def person(x,y,size=1):
        p.drawEllipse(QtCore.QRectF(x-4*size,y,8*size,8*size));p.drawArc(QtCore.QRectF(x-8*size,y+11*size,16*size,15*size),0,180*16)
    if kind=='players':person(20,6,1.1)
    elif kind=='teams':person(11,9,.75);person(29,9,.75);person(20,4,1)
    elif kind=='coaches':
        p.drawRoundedRect(QtCore.QRectF(9,8,23,28),3,3);p.drawRoundedRect(QtCore.QRectF(15,4,11,7),2,2)
        for y in (18,24,30):p.drawLine(15,y,26,y)
    elif kind=='jerseys':
        path=QtGui.QPainterPath();path.moveTo(12,5)
        for x,y in [(6,10),(3,19),(11,22),(12,35),(29,35),(30,22),(37,19),(34,10),(28,5),(25,10),(16,10),(12,5)]:path.lineTo(x,y)
        p.drawPath(path);p.drawLine(18,19,23,19);p.drawLine(23,19,20,28)
    elif kind=='tables':
        p.drawRoundedRect(QtCore.QRectF(5,7,30,27),2,2)
        for y in (16,25):p.drawLine(5,y,35,y)
        for x in (15,25):p.drawLine(x,7,x,34)
    elif kind=='trade':
        for x1,y,x2 in [(7,12,33),(33,28,7)]:p.drawLine(x1,y,x2,y)
        p.drawLine(27,6,33,12);p.drawLine(27,18,33,12);p.drawLine(13,22,7,28);p.drawLine(13,34,7,28)
        p.drawEllipse(QtCore.QRectF(16,16,9,9))
    else:
        p.drawRoundedRect(QtCore.QRectF(5,8,30,26),3,3);p.drawEllipse(QtCore.QRectF(23,13,5,5));path=QtGui.QPainterPath();path.moveTo(7,31);path.lineTo(17,19);path.lineTo(23,26);path.lineTo(28,21);path.lineTo(34,31);p.drawPath(path)
    p.end();return QtGui.QIcon(pm)
