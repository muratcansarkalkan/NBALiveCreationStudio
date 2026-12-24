# SPDX-License-Identifier: GPL-3.0-only
"""Optional comparison against the retained v0.0.36 C++ core; pass compiled bridge."""
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nba_live_studio.dbf import DbfTable
from nba_live_studio import calculations as calc
from fixtures import make_dbf,roster_fixture


def run(bridge,*args,operations):
    return subprocess.run([str(bridge),*map(str,args)],input=json.dumps(operations).encode(),capture_output=True,check=True).stdout


def main():
    bridge=Path(sys.argv[1]).resolve();rng=random.Random(2006);dbf_cases=auto_cases=0
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        raw=make_dbf([('ID','N',6),('TEXT','C',20),('INTEGER','N',8),('DECIMAL','F',10,2),('FLAG','L',1),('EXTRA','C',12)],[dict(ID=1,TEXT='source',INTEGER=35,DECIMAL=1.25,FLAG=True,EXTRA='unchanged'),dict(ID=2,TEXT='deleted')],deleted=[1])
        filename=temp/'table.dbf';filename.write_bytes(raw)
        for i in range(100):
            operations=[dict(kind='set',row=0,field='TEXT',value=f'Edited {i}'),dict(kind='set',row=0,field='INTEGER',value=rng.uniform(-100,100)),dict(kind='set',row=0,field='DECIMAL',value=rng.choice([.125,.135,2.675,-2.675,1.005,2.5,-2.5,rng.uniform(-100,100)])),dict(kind='default',values=dict(ID=i+3,TEXT='independent',FLAG=bool(i%2))),dict(kind='clone',row=0,values=dict(ID=i+200,TEXT='copied'))]
            table=DbfTable(raw)
            for op in operations:
                if op['kind']=='set':table.set(op['row'],op['field'],op['value'])
                else:table.append(op['values'],op.get('row') if op['kind']=='clone' else None)
            actual=run(bridge,'dbf',filename,operations=operations)
            if actual!=table.bytes():
                first=next(j for j,(a,b) in enumerate(zip(actual,table.bytes())) if a!=b)
                raise AssertionError((i,first,actual[first-8:first+12],table.bytes()[first-8:first+12]))
            dbf_cases+=1
        folder=roster_fixture(temp/'roster')
        for game in ['05','06']:
            operations=[];expected=[]
            for i in range(1000):
                player={f:rng.randint(0,99) for f in calc.RATINGS}
                # Thresholds and all-eligible cases supplement random low eligibility.
                if i<100:player={f:80+i%20 for f in calc.RATINGS}
                player.update(POSITION=i%5,SUPERSTAR=rng.choice([0,1,2,4,8,16,32,64,128,255,144]))
                appearance=dict(HEIGHT=rng.randint(60,96),WEIGHT=rng.randint(100,450))
                op=dict(players=player,appearance=appearance,preserve=bool(i%2),force=bool(i%3));operations.append(op)
                p=DbfTable.load(folder/'players.dbf');a=DbfTable.load(folder/'appearance.dbf')
                for field,value in player.items():p.set(0,field,value)
                for field,value in appearance.items():a.set(0,field,value)
                info=calc.fss(p,0,op['preserve'],op['force'])
                expected.append({'values':calc.all_values(game,p,a,0,0,op['preserve'],op['force']),'scores':{str(k):v for k,v in info['scores'].items()},'valid':info['valid'],'active':info['active'],'recommended':info['recommended']})
            actual=json.loads(run(bridge,'auto',folder/'players.dbf',folder/'appearance.dbf',game,operations=operations))
            if actual!=expected:
                i=next(i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b);raise AssertionError((game,i,actual[i],expected[i]))
            auto_cases+=len(expected)
    print(json.dumps({'dbf_byte_comparisons_matched':dbf_cases,'calculation_cases_matched':auto_cases,'random_seed':2006,'reference':'v0.0.36 C++ DbfTable / AutoCalc'},indent=2))

if __name__=='__main__':main()
