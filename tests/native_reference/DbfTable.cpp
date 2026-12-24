#include "DbfTable.h"
#include <QFile>
#include <QFileInfo>
#include <QSaveFile>
#include <QVariant>
#include <cmath>
#include <limits>

static quint16 le16(const QByteArray &b, int o){
    return quint8(b[o]) | (quint16(quint8(b[o+1])) << 8);
}
static quint32 le32(const QByteArray &b, int o){
    return quint8(b[o]) | (quint32(quint8(b[o+1]))<<8) | (quint32(quint8(b[o+2]))<<16) | (quint32(quint8(b[o+3]))<<24);
}

bool DbfTable::load(const QString &path, QString *error){
    m_path=path; m_fields.clear(); m_rows.clear(); m_recordIndices.clear(); m_fieldIndex.clear(); m_changes.clear(); m_structuralDirty=false; m_structuralDescriptions.clear();
    QFile f(path);
    if(!f.open(QIODevice::ReadOnly)){ if(error)*error=f.errorString(); return false; }
    m_original=f.readAll();
    if(m_original.size()<32){ if(error)*error="DBF header is truncated"; return false; }
    quint32 recordCount=le32(m_original,4); m_headerLen=le16(m_original,8); m_recordLen=le16(m_original,10);
    if(m_headerLen<33 || m_recordLen<1 || m_original.size()<m_headerLen){ if(error)*error="Invalid DBF header"; return false; }
    int off=32, recordOff=1;
    while(off+32<=m_headerLen && quint8(m_original[off])!=0x0D){
        QByteArray d=m_original.mid(off,32);
        QByteArray rawName=d.left(11); int nul=rawName.indexOf('\0'); if(nul>=0)rawName.truncate(nul);
        DbfField fld; fld.name=QString::fromLatin1(rawName).trimmed(); fld.type=d[11]; fld.length=quint8(d[16]); fld.decimals=quint8(d[17]); fld.offset=recordOff;
        if(fld.name.isEmpty() || fld.length<=0){ if(error)*error="Invalid DBF field descriptor"; return false; }
        m_fieldIndex.insert(fld.name.toUpper(),m_fields.size()); m_fields.push_back(fld); recordOff+=fld.length; off+=32;
    }
    if(recordOff!=m_recordLen){ if(error)*error=QString("Record layout mismatch: fields=%1 header=%2").arg(recordOff).arg(m_recordLen); return false; }
    for(quint32 physical=0;physical<recordCount;++physical){
        int rs=m_headerLen+int(physical)*m_recordLen; if(rs+m_recordLen>m_original.size()) break;
        QByteArray rec=m_original.mid(rs,m_recordLen); if(rec[0]=='*') continue;
        QStringList row; int pos=1;
        for(const auto &fld:m_fields){ QByteArray raw=rec.mid(pos,fld.length); pos+=fld.length; row<<decode(fld,raw); }
        m_rows.push_back(row); m_recordIndices.push_back(int(physical));
    }
    return true;
}

QString DbfTable::decode(const DbfField &f,const QByteArray &raw) const{
    QString txt=QString::fromLatin1(raw);
    // Some NBA Live DBFs use NUL padding even for numeric fields. Normalize it for display/parsing.
    txt.remove(QChar('\0'));
    if(f.type=='C'){ while(txt.endsWith(' ')) txt.chop(1); return txt; }
    if(f.type=='L'){
        const QString ls=txt.trimmed().toUpper(); const QChar c=ls.isEmpty()?QChar():ls[0];
        if(c=='T'||c=='Y')return "True"; if(c=='F'||c=='N')return "False"; return {};
    }
    return txt.trimmed();
}

int DbfTable::fieldIndex(const QString &name) const { return m_fieldIndex.value(name.toUpper(),-1); }
const DbfField *DbfTable::field(const QString &name) const { int i=fieldIndex(name); return i>=0 ? &m_fields[i] : nullptr; }
QString DbfTable::value(int row,const QString &fieldName) const{
    int c=fieldIndex(fieldName); if(row<0||row>=m_rows.size()||c<0||c>=m_rows[row].size()) return {};
    QString key=QString::number(m_recordIndices[row])+"|"+m_fields[c].name.toUpper();
    if(m_changes.contains(key)) return decode(m_fields[c],m_changes.value(key));
    return m_rows[row][c];
}
QVariant DbfTable::typedValue(int row,const QString &fieldName) const{
    const DbfField *f=field(fieldName); if(!f)return {};
    QString s=value(row,fieldName);
    if(f->type=='L') return s.compare("True",Qt::CaseInsensitive)==0;
    if(f->type=='N'||f->type=='F'){
        if(s.isEmpty())return {};
        bool ok=false; if(f->decimals){double d=s.toDouble(&ok);return ok?QVariant(d):QVariant(s);} int n=s.toInt(&ok); return ok?QVariant(n):QVariant(s);
    }
    return s;
}

int DbfTable::recordStartForRow(int row) const{
    if(row<0||row>=m_recordIndices.size())return -1;
    return m_headerLen + m_recordIndices[row]*m_recordLen;
}
QByteArray DbfTable::rawValue(int row,const QString &fieldName) const{
    const DbfField *f=field(fieldName); int rs=recordStartForRow(row); if(!f||rs<0)return {};
    QString key=QString::number(m_recordIndices[row])+"|"+f->name.toUpper();
    if(m_changes.contains(key))return m_changes.value(key);
    return m_original.mid(rs+f->offset,f->length);
}

QByteArray DbfTable::encode(const DbfField &f,const QVariant &value,QString *error) const{
    if(f.type=='C'){
        QByteArray r=value.isNull()?QByteArray():value.toString().toLocal8Bit();
        if(r.size()>f.length){if(error)*error=QString("%1 exceeds %2 bytes").arg(f.name).arg(f.length);return {};}
        return r.leftJustified(f.length,' ');
    }
    if(f.type=='L'){
        bool b=false;
        if(value.metaType().id()==QMetaType::Bool)b=value.toBool();
        else {QString s=value.toString().trimmed().toLower();b=(s=="1"||s=="t"||s=="true"||s=="y"||s=="yes");}
        QByteArray r(1,b?'T':'F'); return r.leftJustified(f.length,' ');
    }
    if(f.type=='N'||f.type=='F'){
        if(value.isNull()||value.toString().trimmed().isEmpty())return QByteArray(f.length,' ');
        bool ok=false; QString s;
        if(f.decimals){double d=value.toDouble(&ok);if(ok)s=QString::number(d,'f',f.decimals);} else {double d=value.toDouble(&ok);if(ok)s=QString::number(qRound64(d));}
        if(!ok){if(error)*error=QString("%1: invalid numeric value").arg(f.name);return {};}
        QByteArray r=s.toLatin1(); if(r.size()>f.length){if(error)*error=QString("%1 value %2 exceeds width %3").arg(f.name,s).arg(f.length);return {};}
        return r.rightJustified(f.length,' ');
    }
    QByteArray r=value.toString().toLatin1(); if(r.size()>f.length){if(error)*error=QString("%1 value too wide").arg(f.name);return {};}
    return r.leftJustified(f.length,' ');
}

bool DbfTable::setValue(int row,const QString &fieldName,const QVariant &value,QString *error){
    const DbfField *f=field(fieldName); int rs=recordStartForRow(row); if(!f||rs<0){if(error)*error="Invalid row or field";return false;}
    QByteArray enc=encode(*f,value,error); if(enc.size()!=f->length)return false;
    QString key=QString::number(m_recordIndices[row])+"|"+f->name.toUpper();
    QByteArray original=m_original.mid(rs+f->offset,f->length);
    if(enc==original)m_changes.remove(key);else m_changes.insert(key,enc);
    return true;
}

QStringList DbfTable::changeDescriptions() const{
    QStringList out;
    for(auto it=m_changes.constBegin();it!=m_changes.constEnd();++it){
        const QStringList parts=it.key().split('|'); if(parts.size()!=2)continue;
        int physical=parts[0].toInt(); const QString fld=parts[1]; const DbfField *f=field(fld); if(!f)continue;
        int visible=m_recordIndices.indexOf(physical); QString oldV;
        int rs=m_headerLen+physical*m_recordLen; oldV=decode(*f,m_original.mid(rs+f->offset,f->length));
        QString newV=decode(*f,it.value()); out<<QString("%1 row %2: %3: %4 -> %5").arg(QFileInfo(m_path).fileName()).arg(visible>=0?visible:physical).arg(fld,oldV,newV);
    }
    if(m_structuralDirty) out.append(m_structuralDescriptions);
    out.sort(); return out;
}
void DbfTable::revertAll(){m_changes.clear();}
QByteArray DbfTable::renderedBytes() const{
    QByteArray data=m_original;
    for(auto it=m_changes.constBegin();it!=m_changes.constEnd();++it){
        QStringList parts=it.key().split('|'); if(parts.size()!=2)continue; int physical=parts[0].toInt(); const DbfField *f=field(parts[1]); if(!f)continue;
        int s=m_headerLen+physical*m_recordLen+f->offset; data.replace(s,f->length,it.value());
    }
    return data;
}
bool DbfTable::saveAs(const QString &path,QString *error) const{
    QFile f(path); if(!f.open(QIODevice::WriteOnly)){if(error)*error=f.errorString();return false;}
    QByteArray data=renderedBytes(); if(f.write(data)!=data.size()){if(error)*error=f.errorString();return false;} return true;
}



int DbfTable::appendDefaultRow(const QHash<QString,QVariant> &overrides,QString *error){
    if(error)error->clear();
    if(m_headerLen<33||m_recordLen<1||m_fields.isEmpty()||m_original.size()<m_headerLen){if(error)*error="Invalid DBF schema";return -1;}
    const quint32 recordCount=le32(m_original,4);
    const qint64 insertAt=qint64(m_headerLen)+qint64(recordCount)*m_recordLen;
    if(insertAt>m_original.size()||recordCount>=quint32(std::numeric_limits<int>::max())){if(error)*error="Invalid DBF record count or truncated data";return -1;}
    QByteArray rec(m_recordLen,' ');
    for(const auto &f:m_fields){
        QVariant value;
        if(f.type=='N'||f.type=='F')value=0;
        else if(f.type=='L')value=false;
        else if(f.type=='C'||f.type=='D')value=QString();
        else {if(error)*error=QString("Cannot initialize unsupported DBF field type %1 (%2)").arg(QChar(f.type)).arg(f.name);return -1;}
        QByteArray enc=encode(f,value,error);if(enc.size()!=f.length)return -1;
        rec.replace(f.offset,f.length,enc);
    }
    for(auto it=overrides.constBegin();it!=overrides.constEnd();++it){
        const DbfField *f=field(it.key());if(!f)continue;
        QByteArray enc=encode(*f,it.value(),error);if(enc.size()!=f->length)return -1;
        rec.replace(f->offset,f->length,enc);
    }
    // No mutation occurs until the entire default record and all overrides encode.
    m_original.insert(qsizetype(insertAt),rec);
    const quint32 newCount=recordCount+1;
    for(int i=0;i<4;++i)m_original[4+i]=char((newCount>>(i*8))&0xFF);
    QStringList row;for(const auto &f:m_fields)row<<decode(f,rec.mid(f.offset,f.length));
    m_rows.push_back(row);m_recordIndices.push_back(int(recordCount));
    m_structuralDirty=true;
    m_structuralDescriptions<<QString("%1: appended record %2 from schema defaults").arg(QFileInfo(m_path).fileName()).arg(recordCount);
    return m_rows.size()-1;
}

int DbfTable::appendClonedRow(int sourceRow,const QHash<QString,QVariant> &overrides,QString *error){
    if(sourceRow<0||sourceRow>=m_rows.size()){if(error)*error="Invalid source row";return -1;}
    if(m_original.size()<m_headerLen){if(error)*error="Invalid DBF state";return -1;}
    quint32 recordCount=le32(m_original,4);
    QByteArray rendered=renderedBytes();
    int srcStart=m_headerLen+m_recordIndices[sourceRow]*m_recordLen;
    if(srcStart<0||srcStart+m_recordLen>rendered.size()){if(error)*error="Source record is outside DBF";return -1;}
    QByteArray rec=rendered.mid(srcStart,m_recordLen);rec[0]=' ';
    // Validate and apply all overrides before mutating the table, so append is atomic.
    for(auto it=overrides.constBegin();it!=overrides.constEnd();++it){const DbfField *f=field(it.key());if(!f)continue;QByteArray enc=encode(*f,it.value(),error);if(enc.size()!=f->length)return -1;rec.replace(f->offset,f->length,enc);}
    int insertAt=m_headerLen+int(recordCount)*m_recordLen;if(insertAt>m_original.size())insertAt=m_original.size();m_original.insert(insertAt,rec);
    quint32 newCount=recordCount+1;m_original[4]=char(newCount&0xFF);m_original[5]=char((newCount>>8)&0xFF);m_original[6]=char((newCount>>16)&0xFF);m_original[7]=char((newCount>>24)&0xFF);
    QStringList row;for(const auto &fld:m_fields)row<<decode(fld,rec.mid(fld.offset,fld.length));m_rows.push_back(row);m_recordIndices.push_back(int(recordCount));
    int newRow=m_rows.size()-1;m_structuralDirty=true;m_structuralDescriptions<<QString("%1: appended record %2 cloned from row %3").arg(QFileInfo(m_path).fileName()).arg(recordCount).arg(sourceRow);return newRow;
}

bool DbfTable::saveInPlace(QString *error){
    if(m_path.isEmpty()){ if(error)*error="No source path is associated with this DBF."; return false; }
    const QByteArray data=renderedBytes();
    QSaveFile f(m_path);
    if(!f.open(QIODevice::WriteOnly)){ if(error)*error=f.errorString(); return false; }
    if(f.write(data)!=data.size()){ if(error)*error=f.errorString(); f.cancelWriting(); return false; }
    if(!f.commit()){ if(error)*error=f.errorString(); return false; }
    // Reload so saved values become the new clean baseline and visible-row data is refreshed.
    return load(m_path,error);
}
