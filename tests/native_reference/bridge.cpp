// SPDX-License-Identifier: GPL-3.0-only
#include "DbfTable.h"
#include "AutoCalc.h"
#include <QCoreApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <iostream>
#include <iterator>
int main(int argc,char** argv){
    QCoreApplication app(argc,argv);if(argc<3)return 2;
    DbfTable p,a;QString error;
    if(!p.load(QString::fromLocal8Bit(argv[2]),&error)){std::cerr<<error.toStdString();return 3;}
    const std::string input((std::istreambuf_iterator<char>(std::cin)),{});
    QJsonParseError parse;auto doc=QJsonDocument::fromJson(QByteArray::fromStdString(input),&parse);
    if(parse.error!=QJsonParseError::NoError)return 4;
    auto overrides=[](const QJsonObject& object){QHash<QString,QVariant> out;for(auto it=object.begin();it!=object.end();++it)out[it.key()]=it.value().toVariant();return out;};
    if(QString::fromLocal8Bit(argv[1])=="dbf"){
        for(const auto& item:doc.array()){
            auto op=item.toObject();const QString kind=op["kind"].toString();
            if(kind=="set"){if(!p.setValue(op["row"].toInt(),op["field"].toString(),op["value"].toVariant(),&error))return 5;}
            else if(kind=="default"){if(p.appendDefaultRow(overrides(op["values"].toObject()),&error)<0)return 6;}
            else if(kind=="clone"){if(p.appendClonedRow(op["row"].toInt(),overrides(op["values"].toObject()),&error)<0)return 7;}
        }
        auto bytes=p.renderedBytes();std::cout.write(bytes.constData(),bytes.size());return 0;
    }
    if(argc<5||!a.load(QString::fromLocal8Bit(argv[3]),&error))return 8;
    QJsonArray results;
    for(const auto& item:doc.array()){
        auto op=item.toObject();DbfTable players=p,appearance=a;
        auto pv=op["players"].toObject(),av=op["appearance"].toObject();
        for(auto it=pv.begin();it!=pv.end();++it)if(players.hasField(it.key()))players.setValue(0,it.key(),it.value().toVariant(),&error);
        for(auto it=av.begin();it!=av.end();++it)if(appearance.hasField(it.key()))appearance.setValue(0,it.key(),it.value().toVariant(),&error);
        auto values=AutoCalc::all(QString::fromLocal8Bit(argv[4]),players,&appearance,0,0,op["preserve"].toBool(),op["force"].toBool());
        auto fss=AutoCalc::fss2006(players,0,op["preserve"].toBool(),op["force"].toBool());
        QJsonObject result,fields,scores;
        for(auto it=values.values.begin();it!=values.values.end();++it)fields[it.key()]=it.value();
        for(auto it=fss.scores.begin();it!=fss.scores.end();++it)scores[QString::number(it.key())]=it.value();
        result["values"]=fields;result["scores"]=scores;result["valid"]=fss.validMask;result["active"]=fss.activeMask;result["recommended"]=fss.recommendedMask;results.append(result);
    }
    std::cout<<QJsonDocument(results).toJson(QJsonDocument::Compact).toStdString();
}
