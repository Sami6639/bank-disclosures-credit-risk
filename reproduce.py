"""Reconstruct article tables, matching rules, rankings and artwork."""
from pathlib import Path
import sys,json,math
import pandas as pd,numpy as np
from scipy.stats import t
from collections import Counter
root=Path(__file__).resolve().parent; path=root/'data';out=root/'results';out.mkdir(exist_ok=True)
def get(s):return pd.read_csv(path/(s+'.csv'),float_precision='round_trip')
def write(f,s):f.to_csv(out/(s+'.csv'),index=False,float_format='%.10g')
tr=get('tr_matches');codes=[e['code'] for e in json.load(open(path/'sozluk.json',encoding='utf8'))]
en=get('international_matches').set_index('key')
terms=[s.split('\t')[0] for s in (path/'terms_en.tsv').read_text(encoding='utf8').splitlines()]
assert len(codes)==63 and len(terms)==24
d=get('observations')
reg=get('international_register').set_index('key')
assert (d[['A0','S0','A1','S1']].apply(lambda a:a.map(reg.date_record)).max(axis=1)==d.limit).all()
assert (d.limit.str[:4].astype(int)<=d.year+1).all()
assert np.allclose(d.post,100*(d.R2-d.R1))
risk=get('risk_sources')
assert risk.url.notna().all()
for j in range(3):
    u=d[['bank','year','R'+str(j),'src'+str(j)]].dropna().copy()
    u['year']+=j;u.columns=['bank','year','value','source']
    assert len(u.merge(risk,on=list(u),validate='m:1'))==len(u)
def comp(x,w,z,s):
    a=z-x;u=(z|s)-(x|w)
    return a,u,[len(a),len(u),len(a-u),len(a&u),len(u-a)]
def domestic(threshold,subset):
    obs={};labels={};cases=[];pairs=[]
    for _,row in tr.iterrows():
        b,y,k=row.bank,row.year,row['set']
        obs.setdefault((b,y,k),set()).update(c for c in subset if row[c]>=threshold)
        labels.setdefault((b,y),[]).append(row.label)
    for b,y,k in sorted(obs):
        if k!='ek' or (b,y-1,k) not in obs:continue
        sets=[obs[b,j,v] for j in (y-1,y) for v in ('ana','ek')]
        a,u,counts=comp(*sets)
        pairs.append([b,y,*counts,sorted(labels[b,y])==sorted(labels[b,y-1])])
        if b=='Türkiye Kalkınma ve Yatırım Bankası' and y==2024:
            for c in sorted(a|u):cases.append([c]+[int(c in s) for s in sets+[a,u]])
    return pd.DataFrame(pairs,columns='bank year G U M shared E fixed'.split()),pd.DataFrame(cases,columns='code M0 S0 M1 S1 A C'.split()).set_index('code')
def international(threshold):
    sets={k:{c for c in terms if v[c]>=threshold} for k,v in en.iterrows()}
    data=[]
    for r in d.itertuples():
        a,u,c=comp(*[sets[key] for key in [r.A1,r.S1,r.A0,r.S0]])
        if threshold==1:
            assert c==[r.G,r.U,r.M,r.G-r.M,r.E] and r.K==len(sets[r.A0])
            assert np.isclose(r.L,np.log(en.loc[r.A0,'words']),atol=1e-6,rtol=0)
        if r.panel:data.append([r.bank,r.year,*c])
    return pd.DataFrame(data,columns='bank year G U M shared E'.split())
dom,case=domestic(1,codes);p=international(1)
write(dom,'domestic_pairs');write(p,'international_pairs')
trace=get('case_trace')
for k in trace.key.unique():
    r=tr[tr.key==k].iloc[0]
    for c in case.index: assert (trace.key.eq(k)&trace.code.eq(c)).sum()==r[c]
case.reset_index().to_csv(out/'case.csv',index=False)
def measures(q):
    eq=q.G==q.U;dif=q.M+q.E>0
    return [len(q),q.G.sum(),q.U.sum(),q.M.sum(),q.shared.sum(),q.E.sum(),(q.M+q.shared+q.E).sum(),dif.sum(),eq.sum(),(eq&dif).sum(),(eq&(q.G==0)).sum(),(q.U<q.G).sum(),(q.U>q.G).sum()]
t2=pd.DataFrame({k:measures(q) for k,q in [('Türkiye',dom),('Labels stable',dom[dom.fixed]),('Labels changed',dom[~dom.fixed]),('International',p),('TR_two',domestic(2,codes)[0]),('INT_two',international(2)),('TR_24',domestic(1,terms)[0])]},index='pairs main combined removed common gained union different equal equal_different both_empty lower higher'.split())
print(t2.to_string());t2.to_csv(out/'Table2_and_extensions.csv')
a=tr[tr.set=='ana'][['bank','year']]
pairs=a.merge(a.assign(year=a.year+1))
f=get('tr_risk')[['bank','year','NPL']]
link=pairs.merge(f.assign(year=f.year-1)).merge(f.assign(year=f.year-2),on=['bank','year']).query('2019<=year<=2023')
panel=d[d.panel];test=d[d.test];assert test.R0.notna().all()
rows=[]
for name,z in [('TR_main',a),('TR_consecutive',pairs),('TR_both',dom),('TR_outcome',link),('TR_paired_outcome',link.merge(dom)),('INT_panel',panel),('INT_forecast',test)]:
    rows.append([name,len(z),z.bank.nunique()])
print(rows);assert [a[1] for a in rows]==[111,97,25,55,9,157,106]
write(pd.DataFrame(rows,columns=['sample','observations','banks']),'Table1')
ref=get('reference_scores');ef=get('reference_effects')
print('Training and test windows')
for y in [2021,2022,2023]:
    a=d[d.train_candidate & (d.year+2<=y)];b=test[test.year==y]
    print(y+2,len(a),a.bank.nunique(),len(b),(~b.bank.isin(a.bank)).sum())
def rank(q,div=4):
    g=q.copy().sort_values(['target','bank'])
    g=g[g.groupby('target').bank.transform('size')>=4].copy()
    g['k']=(g.groupby('target').bank.transform('size')+div-1)//div
    for x in ['financial','A','U','base']:
        g['rank_'+x]=g.groupby('target')[x].rank(method='first',ascending=False).astype(int)
        g['sel_'+x]=g['rank_'+x]<=g.k
    g['decision']=np.select([g.sel_A&g.sel_U,g.sel_A,g.sel_U],['both','exit','enter'],default='neither')
    g['positive']=g.actual.clip(lower=0);g['rise']=g.actual>0;g['zero']=0
    return g
def mae(q):
    def mean(h):return ((h.U-h.actual).abs()-(h.A-h.actual).abs()).mean()
    n=q.bank.nunique();m=mean(q)
    j=[mean(q[q.bank!=b]) for b in q.bank.unique()]
    w=t.ppf(.975,n-1)*np.sqrt(n-1)*np.std(j)
    return [m,m-w,m+w]
def stats(q,div=4):
    r=rank(q,div)
    return dict(n_errors=len(q),n_rank=len(r),slots=r.groupby('target').k.first().sum(),changes=(r.decision=='exit').sum(),all_increase=r.positive.sum(),**{'sumpos_'+i:r.loc[r['sel_'+i],'positive'].sum() for i in ['A','U','base','financial']},**dict(zip(['mae_gap','lo','hi'],mae(q))))
def annualnull(r):
    # Exact finite distribution under independent, uniform sampling of k places per year.
    pm=Counter({0:1})
    for _,g in r.groupby('target'):
        k=int(g.k.iloc[0]);dp=[Counter() for _ in range(k+1)];dp[0][0]=1
        assert np.allclose(g.positive,np.round(g.positive))
        for x in g.positive:
            for j in range(k,0,-1):
                for v,c in dp[j-1].items():dp[j][v+int(x)]+=c
        assert sum(dp[k].values())==math.comb(len(g),k)
        a=Counter()
        for u,n in pm.items():
            for v,c in dp[k].items():a[u+v]+=n*c
        pm=a
    prob=pd.Series({k:v/sum(pm.values()) for k,v in sorted(pm.items())})
    cs=prob.cumsum()
    print('Uniform mean, central 95% endpoints (bp)',np.dot(prob.index,prob),[cs[cs>=x].index[0] for x in [.025,.975]])
    prob.rename('probability').to_csv(out/'uniform_allocation.csv',index_label='total_bp')
if len(sys.argv)>1:
    from refit import enrich,effects,forecast
    z=enrich(d,sys.argv[1]);ef=effects(z,ef)
    scores=pd.concat([forecast(z,mode,10) for mode in ref['mode'].unique()])
    key=['mode','target','bank'];cx=['actual','financial','base','A','U']
    x=ref.set_index(key).sort_index();y=scores.set_index(key).sort_index()
    assert x.index.equals(y.index) and np.allclose(x[cx],y[cx],atol=1e-6,rtol=0)
    print('Max forecast deviation:',abs(x[cx]-y[cx]).max().max())
    pen=pd.DataFrame([dict(penalty=i,**stats(forecast(z,'rolling',i))) for i in (1,10,100)])
    print(pen.to_string(index=False));write(pen,'penalties')
else:
    print('Using stored forecasts and slope estimates. No licensed refit performed.')
    write(get('reference_penalties'),'penalties')
write(ef,'Table3_and_extensions')
v=ref.query("mode=='rolling'").merge(test[['bank','year','market','group','G','U','post']].rename(columns={'U':'combined_count'}).assign(target=test.year+2),on=['bank','target'],validate='1:1')
assert len(v)==106 and np.allclose(v.actual,v.post)
r=rank(v);write(r,'ranks');annualnull(r)
t4=r[['zero','financial','base','A','U']].sub(r.actual,axis=0).abs()
t4=t4.groupby(r.target).mean().T.assign(pooled=t4.mean());t4.loc['gap']=t4.loc['U']-t4.loc['A']
t4.to_csv(out/'Table4.csv')
r.groupby('decision').agg(bank_years=('bank','size'),rising=('rise','sum'),bp=('positive','sum')).to_csv(out/'Table5.csv')
m=pd.DataFrame([dict(divisor=k,**stats(v,k)) for k in [5,4,3]])
assert list(m.sumpos_A)==[132,159,188] and list(m.sumpos_U)==[116,116,155]
write(m,'capacities')
q=pd.DataFrame([dict(model=mode,**stats(g)) for mode,g in ref.groupby('mode')]+[dict(model=mode,**stats(g)) for mode,g in [('outside',v[v.market!='China']),('latest',v[v.group=='latest']),('eight',v[v.group!='initial'])]])
print(q.to_string(index=False));write(q,'stress')
omit=[]
for field in ['bank','market','target']:
    for k in sorted(v[field].unique()):
        b=rank(v[v[field]!=k]);omit.append([field,k,b.loc[b.sel_U,'positive'].sum()-b.loc[b.sel_A,'positive'].sum()])
write(pd.DataFrame(omit,columns=['field','omitted','capture_difference_bp']),'omissions')
print('Omission range',min(k[-1] for k in omit),max(k[-1] for k in omit))
write(pd.DataFrame([dict(year=y,forecasts=len(g),places=int(g.k.iloc[0]),total=g.positive.sum(),annual=g[g.sel_A].positive.sum(),combined=g[g.sel_U].positive.sum(),uniform=g.k.iloc[0]*g.positive.mean()) for y,g in r.groupby('target')]),'S5_annual')
# Draw only the four figures used in the integrated article.
from check_findings import validate
from article_outputs import export
licensed=Path(sys.argv[1]) if len(sys.argv)>1 else None
checks=root/'checks.csv'
review=pd.read_csv(path/'source_audit.csv')
assert len(review)==569 and int(review.file_match.sum())==561
assert (review.changes_model_input=='no').all()
# The source audit is an archived record. No report text is fetched.
if licensed:
    import audit_methods
    audit_methods.main(root,licensed,out/'refitted')
    checks=out/'refitted'/'checks.csv'
    recorded=pd.read_csv(root/'checks.csv').set_index('check')
    repeated=pd.read_csv(checks).set_index('check').loc[recorded.index]
    assert recorded.years.equals(repeated.years)
    np.testing.assert_allclose(repeated.drop(columns='years'),recorded.drop(columns='years'),atol=2e-6,rtol=0)
    pd.testing.assert_frame_equal(pd.read_csv(path/'windows.csv'),pd.read_csv(out/'refitted'/'windows.csv'))
rows_checked=validate(root,licensed,checks)
export(root,rows_checked,checks)
print('Completed')
