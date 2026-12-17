"""Ablate setup/payoff skills on identical finalist gear, routes and independent seeds."""
import json,itertools
import dev13_melee as d
def main():
    data=d.read('comparison_DEV0.13.json')
    rows=[]
    for i,r in enumerate(data['rows']):
        q=r['character'];pol='viper_only' if q['family']=='dagger' else 'perforate_only'
        # Same seed as original finalist tests; independent from heuristic selection.
        rs={k:d.avg(q,d.common.SCENARIOS[k],pol,8,31019) for k in ('boss_mobile','boss_hard','pack_dense','pack_rare')}
        rows.append({'row':i,'name':q['name'],'stage':q['stage'],'family':q['family'],'policy':q['policy'],'ablation':pol,'results':rs})
    grid=[]
    for pol in ('shroud','leap','fireball','sword'):
        i,r=max(((i,r) for i,r in enumerate(data['rows']) if r['character']['stage']=='endgame_economy_links' and r['character']['policy']==pol),key=lambda a:a[1]['results']['boss_mobile']['dps'])
        q=r['character']
        axes=({'drill_ticks':(1,2,4),'bleed_moving_fraction':(0,.5,1)} if pol=='sword' else {'knife_overlap':(1,2,3),'detonation_coverage':(.4,.75,1)})
        for vals in itertools.product(*axes.values()):
            setup=dict(zip(axes,vals));sc=dict(d.common.SCENARIOS['boss_mobile'],**setup)
            grid.append({'row':i,'policy':pol,'assumptions':setup,'result':d.avg(q,sc,'default',8,42109)})
    out={'runs':len(rows)*4*8,'grid_runs':len(grid)*8,'rows':rows,'independent_grid':grid}
    (d.ROOT/'ablation_DEV0.13.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
    print('ablation',out['runs'],len(rows))
if __name__=='__main__':main()
