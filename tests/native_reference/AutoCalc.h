#pragma once
#include <QHash>
#include <QString>
#include <QStringList>
class DbfTable;

namespace AutoCalc {
struct Result { QHash<QString,int> values; QStringList notes; };
struct FssInfo {
    int validMask{};
    int recommendedMask{};
    int activeMask{};
    QHash<int,int> scores;
};

int overall2005(const DbfTable &players,int row);
int overall2006(const DbfTable &players,int row);
Result derived2006(const DbfTable &players,const DbfTable *appearance,int prow,int arow);
FssInfo fss2006(const DbfTable &players,int row,bool preserveExisting=true,bool forceEnable=false);
Result superstar2006(const DbfTable &players,int row,bool preserveExisting=true,bool forceEnable=false);
Result all(const QString &game,const DbfTable &players,const DbfTable *appearance,int prow,int arow,bool preserveFss=true,bool forceEnableFss=false);
QStringList superstarNames(int mask);
QString fssName(int bit);
QList<int> fssOffenseBits();
QList<int> fssDefenseBits();
bool isFssOffenseBit(int bit);
bool isFssDefenseBit(int bit);
int fssDunkPackOverride(int activeMask);
}
