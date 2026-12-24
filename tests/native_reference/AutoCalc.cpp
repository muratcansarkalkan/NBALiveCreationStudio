#include "AutoCalc.h"
#include "DbfTable.h"
#include <algorithm>
#include <array>
#include <cmath>

namespace {
int iv(const DbfTable &t,int row,const QString &f,int def=0){bool ok=false;int v=t.value(row,f).toInt(&ok);return ok?v:def;}
const QStringList abilities={"FGPBASE","THREEPTBAS","FTPBASE","DNKABILITY","STLABILITY","BLKABILITY","OREABILITY","DREABILITY","BALABILITY","OFFABILITY","DEFABILITY","SPEED","QUICK","JUMP","DRIBBLE","DSTRENGTH","DHARDY","DSHOOTRANG","FATIGUE","INSIDESC","THREEPTATT","PRIMACY"};
std::array<int,22> attrs(const DbfTable&t,int row){std::array<int,22>a{};for(int i=0;i<22;++i)a[i]=iv(t,row,abilities[i]);return a;}
int overall(const DbfTable&t,int row,bool is05){
 static const int tab[5][22]={
 {100,100,100,120,100,120,120,120,100,100,100,100,100,100,100,120,100,0,100,120,0,100},
 {100,100,100,120,100,120,120,120,100,100,100,100,100,100,100,120,100,0,100,120,0,100},
 {100,120,100,100,100,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,100},
 {100,120,100,100,100,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,100},
 {100,100,100,100,120,100,100,100,120,100,100,120,120,100,120,100,100,0,100,100,0,100}};
 auto a=attrs(t,row);int p=std::clamp(iv(t,row,"POSITION"),0,4);long long sum=0;
 for(int i=0;i<22;++i){int w=tab[p][i];if(!is05 && (i==21))w=0;sum+=1LL*a[i]*w;}
 if(is05){int playervalue=int(std::lround(33.0*sum/1000.0));return std::clamp(int(std::lround((playervalue-1500)*0.00025641025*99.0)),0,99);}
 int playervalue=int(std::lround(sum*0.01));return std::clamp(int(std::lround((playervalue-100)*0.06666667)),0,99);
}
int shootRange(int r){if(r<=9)return r>0?13:12;if(r<=19)return 15;if(r<=29)return 18;if(r<=49)return 20;if(r<=59)return 23;return 25;}
int threeAtt(int r){if(r>80)return 40;if(r>60)return 20;if(r>40)return 15;if(r>20)return 10;return 0;}
int dunkPack(int h,int d,int w){
 if(h<72){if(d>=60)return d>=85?14:5;return 1;}
 if(h>=78){if(h>=83){if(h>=86)return 4*(d>30)+2;if(d<=30)return 2;if(d<60)return 11;if(d>=85)return w<300?15:6;return 6;}if(d<=30)return 2;if(d<50)return 11;if(d<70)return 8;if(d>=85)return 15;return 6;}
 if(d<=49)return 11;if(d<70)return 14;if(d>=85)return 9;return 16;
}
int scoreArea(int h,int dr,int th,int in){int result=1;if(h<=77&&dr>=70)result=6;if(h>=78){if(th<70)return in>=70?9:4;result=in<70?4:10;}if(h<=77&&dr<70)return 2;return result;}
int threeSty(int h,int th){if(h<=73)return th>=40?1:3;if(h<=77)return th>=40?((th<70)+4):6;if(h<=80)return th>=40?(2*(th<70)+5):6;if(h>83)return th>=50?(2*(th<80)+8):9;return th>=40?(2*(th>=70)+6):10;}
struct Rule{const char*name;int bit;bool offense;const char*f1;int m1;const char*f2;int m2;const char*f3;int m3;int w[5];};
const Rule rules[]={
 {"Highflyer",0x04,true,"DNKABILITY",85,"JUMP",85,"SPEED",75,{50,90,100,100,59}},
 {"Playmaker",0x01,true,"BALABILITY",80,"OFFABILITY",81,"DRIBBLE",85,{50,70,90,95,100}},
 {"Power",0x20,true,"DNKABILITY",85,"DSTRENGTH",85,"DHARDY",80,{100,100,88,72,50}},
 {"Outside Scorer",0x02,true,"FGPBASE",80,"OFFABILITY",87,"DRIBBLE",80,{50,75,100,100,100}},
 {"Inside Scorer",0x40,true,"FGPBASE",75,"OFFABILITY",85,"INSIDESC",80,{100,95,95,85,65}},
 {"3 Point Shooter",0x08,true,"THREEPTBAS",80,"FGPBASE",80,"FTPBASE",85,{50,75,100,100,100}},
 {"Outside Stopper",0x10,false,"STLABILITY",80,"QUICK",85,"DEFABILITY",80,{50,70,100,100,100}},
 {"Inside Stopper",0x80,false,"BLKABILITY",80,"DEFABILITY",80,"DREABILITY",80,{100,100,88,70,55}}};
int bestBit(const std::array<int,8>&scores,bool offense){int bestScore=0,bestBit=0;for(int i=0;i<8;++i){if(rules[i].offense!=offense)continue;if(scores[i]>bestScore){bestScore=scores[i];bestBit=rules[i].bit;}}return bestBit;}
int firstValidExistingBit(int mask,int valid,bool offense){for(const auto&r:rules)if(r.offense==offense&&(mask&r.bit)&&(valid&r.bit))return r.bit;return 0;}
}
namespace AutoCalc {
int overall2005(const DbfTable&p,int r){return overall(p,r,true);} int overall2006(const DbfTable&p,int r){return overall(p,r,false);}
Result derived2006(const DbfTable&p,const DbfTable*a,int pr,int ar){Result out;if(!a||ar<0)return out;int h=iv(*a,ar,"HEIGHT"),w=iv(*a,ar,"WEIGHT"),th=iv(p,pr,"THREEPTBAS");out.values["DSHOOTRANG"]=shootRange(th);out.values["THREEPTATT"]=threeAtt(th);out.values["THREEPTSTY"]=threeSty(h,th);out.values["SCOREAREA"]=scoreArea(h,iv(p,pr,"DRIBBLE"),th,iv(p,pr,"INSIDESC"));out.values["DUNKPACK"]=dunkPack(h,iv(p,pr,"DNKABILITY"),w);return out;}
FssInfo fss2006(const DbfTable&p,int row,bool preserveExisting,bool forceEnable){FssInfo out;int pos=std::clamp(iv(p,row,"POSITION"),0,4);std::array<int,8> scores{};
 for(int i=0;i<8;++i){const Rule&r=rules[i];int vals[3]={iv(p,row,r.f1),iv(p,row,r.f2),iv(p,row,r.f3)},mins[3]={r.m1,r.m2,r.m3};bool ok=true;int total=0;for(int j=0;j<3;++j){if(vals[j]<mins[j]){ok=false;break;}total+=vals[j]-mins[j]+1;}scores[i]=ok?(total*r.w[pos])/100:0;if(scores[i]>0)out.validMask|=r.bit;out.scores.insert(r.bit,scores[i]);}
 const int bestOff=bestBit(scores,true),bestDef=bestBit(scores,false);out.recommendedMask=bestOff|bestDef;
 const int existing=iv(p,row,"SUPERSTAR");
 if(!forceEnable && existing==0){out.activeMask=0;return out;}
 if(preserveExisting && existing!=0){
    // Preserve authored/manual choices independently on offense and defense while they remain eligible.
    // A deliberately empty side remains empty; invalid selected bits fall back to the best eligible type.
    const int existingOffMask=existing&0x6F; // six offensive bits
    const int existingDefMask=existing&0x90; // two defensive bits
    int off=existingOffMask?firstValidExistingBit(existing,out.validMask,true):0;
    int def=existingDefMask?firstValidExistingBit(existing,out.validMask,false):0;
    if(existingOffMask&&off==0)off=bestOff;
    if(existingDefMask&&def==0)def=bestDef;
    out.activeMask=off|def;
 }else out.activeMask=out.recommendedMask;
 return out;}
Result superstar2006(const DbfTable&p,int row,bool preserveExisting,bool forceEnable){Result out;FssInfo f=fss2006(p,row,preserveExisting,forceEnable);out.values["SUPERSTAR"]=f.activeMask;out.values["VALIDSSTAR"]=f.validMask;int dp=fssDunkPackOverride(f.activeMask);if(dp>=0)out.values["DUNKPACK"]=dp;return out;}
Result all(const QString&game,const DbfTable&p,const DbfTable*a,int pr,int ar,bool preserveFss,bool forceEnableFss){Result out;out.values["OVERALLRTG"]=(game.contains("05")?overall2005(p,pr):overall2006(p,pr));if(game.contains("06")){auto d=derived2006(p,a,pr,ar);for(auto i=d.values.begin();i!=d.values.end();++i)out.values[i.key()]=i.value();auto s=superstar2006(p,pr,preserveFss,forceEnableFss);for(auto i=s.values.begin();i!=s.values.end();++i)out.values[i.key()]=i.value();}else if(a&&ar>=0)out.values["DUNKPACK"]=dunkPack(iv(*a,ar,"HEIGHT"),iv(p,pr,"DNKABILITY"),iv(*a,ar,"WEIGHT"));return out;}
QStringList superstarNames(int mask){QStringList n;for(const auto&r:rules)if(mask&r.bit)n<<r.name;return n;}
QString fssName(int bit){for(const auto&r:rules)if(r.bit==bit)return r.name;return bit==0?QString("None"):QString("Unknown (%1)").arg(bit);}
QList<int> fssOffenseBits(){return {0x02,0x40,0x20,0x04,0x08,0x01};}
QList<int> fssDefenseBits(){return {0x10,0x80};}
bool isFssOffenseBit(int bit){for(const auto&r:rules)if(r.bit==bit)return r.offense;return false;}
bool isFssDefenseBit(int bit){for(const auto&r:rules)if(r.bit==bit)return !r.offense;return false;}
int fssDunkPackOverride(int activeMask){if(activeMask&0x04)return 19;if(activeMask&0x20)return 18;if(activeMask&0x02)return 20;if(activeMask&0x40)return 21;return -1;}
}
