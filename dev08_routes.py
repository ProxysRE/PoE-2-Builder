import json
from pathlib import Path
import crossclass as cc
ROOT=Path(__file__).parent
def profiles():
    def p(tags):
        return {'weapon':'staff','boss':tags,'clear':tags,'anchors':[],'cdr':.05,'freeze':0,'base_crit':.13}
    cc.PROFILES['elemental_caster']=p({'spell':1,'elemental':1,'fire':.6,'cold':.7,'lightning':.8,'area':.75,'projectile':.5})
    cc.PROFILES['bone_caster']=p({'spell':1,'physical':1,'area':.8,'projectile':1})
profiles()
def main():
    rows=[]
    for p,classes in [('elemental_caster',('Sorceress','Monk','Druid')),('bone_caster',('Druid','Witch','Monk'))]:
        for cl in classes:
            r=cc.compute(p,cl,anchor_mode='free');rows.append(r);print(p,cl,r.get('infeasible','ok'),flush=True)
    (ROOT/'caster_routes.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
