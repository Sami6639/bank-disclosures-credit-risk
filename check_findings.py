"""Numerical cross-check for Section 4. Read locally, no uploads.
Input: extracted S2_Replication directory and the checks.csv supplied with this file.
If licensed data are present, optionally recompute panel and forecast coefficients.
"""
from pathlib import Path
import argparse
import json
import sys
from math import ceil, sqrt
from collections import Counter
import pandas as pd
import numpy as np
from scipy.stats import t as t_dist

def near(left,right,atol=2e-6):
    np.testing.assert_allclose(left,right,atol=atol,rtol=0)

def entries(data,z):
    tr=pd.read_csv(data/'tr_matches.csv')
    en=pd.read_csv(data/'international_matches.csv').set_index('key')
    tc=[v['code'] for v in json.loads((data/'sozluk.json').read_text(encoding='utf-8'))]
    ec=[s.split('\t')[0] for s in (data/'terms_en.tsv').read_text(encoding='utf-8').splitlines()]
    assert tr.key.nunique()==len(tr)==157 and len(en)==en.index.nunique()==412
    assert len(tc)==63 and len(ec)==24
    assert tr[tc].notna().all().all() and en[ec].notna().all().all()
    def calc(a0,s0,a1,s1,cut):
        m=(a1>=cut)&(a0<cut)
        c=((a1>=cut)|(s1>=cut))&(a0<cut)&(s0<cut)
        return [int(v.sum()) for v in [m,c,m&~c,m&c,c&~m]],m,c
    rows={}; case=None
    for sub,threshold,codes in [('Türkiye',1,tc),('TR_two',2,tc),('TR_24',1,ec)]:
        cols=tr.groupby(['bank','year','set'])[codes].max()
        labs=tr.groupby(['bank','year']).label.apply(lambda a:tuple(sorted(a)))
        rr=[]
        for bank,y,role in cols.index:
            if role!='ek' or (bank,y-1,'ek') not in cols.index:continue
            vals=[cols.loc[(bank,yr,role)].values for yr in (y-1,y) for role in ['ana','ek']]
            counts,m,c=calc(*vals,threshold)
            rr.append([bank,y,*counts,labs.loc[bank,y]==labs.loc[bank,y-1]])
            if sub=='Türkiye' and bank=='Türkiye Kalkınma ve Yatırım Bankası' and y==2024:
                case=pd.DataFrame(np.array([np.array(a)>0 for a in vals]+[m,c],int).T,index=codes,columns='M0 S0 M1 S1 A C'.split())
                case=case[case.A+case.C>0].sort_index()
        q=pd.DataFrame(rr,columns='bank year G U M shared E fixed'.split())
        rows[sub]=q
        if sub=='Türkiye':
            rows['Labels stable']=q[q.fixed]
            rows['Labels changed']=q[~q.fixed]
    zz=[]
    for cut,name in [(1,'International'),(2,'INT_two')]:
        x=z.copy();rr=[]
        for i,v in x.iterrows():
            vals=[en.loc[v[a],ec].values.astype(float) for a in ['A1','S1','A0','S0']]
            counts,m,c=calc(*vals,cut)
            k=int((vals[2]>=cut).sum())
            if cut==1: near([v.G,v.U,v.M,v.G-v.M,v.E,v.K],counts+[k])
            x.loc[i,['G','U','K']]=[counts[0],counts[1],k]
            if v.panel:rr.append([v.bank,v.year,*counts])
        rows[name]=pd.DataFrame(rr,columns='bank year G U M shared E'.split())
        zz.append(x)
    desc={}
    for k,v in rows.items():
        same=v.G.eq(v.U);diff=(v.M+v.E)>0
        assert (v.U==v.G-v.M+v.E).all() and not v.duplicated(['bank','year']).any()
        desc[k]=[len(v),v.G.sum(),v.U.sum(),v.M.sum(),v.shared.sum(),v.E.sum(),(v.G+v.E).sum(),diff.sum(),same.sum(),(same&diff).sum(),(same&v.G.eq(0)).sum(),(v.G>v.U).sum(),(v.G<v.U).sum()]
    counts=pd.DataFrame(desc,index='pairs main combined removed common gained union different equal equal_different both_empty lower higher'.split())
    return counts,case,zz

def interval(points):
    v=np.array(points,float)
    return t_dist.ppf(.975,len(v)-1)*sqrt((len(v)-1)*np.mean((v-v.mean())**2))

def panel(z,omit_loans):
    def estimate(a):
        v=['K','L','F']+([] if omit_loans else ['Loans'])
        design=np.column_stack([np.ones(len(a)),pd.get_dummies(a.bank,drop_first=True,dtype=float),
                                pd.get_dummies(a.year,drop_first=True,dtype=float),a[v]])
        return np.array([np.linalg.lstsq(np.column_stack([design,a[ct]]),a.post,rcond=None)[0][-1] for ct in ['G','U']])
    f,g=estimate(z)
    gaps=[np.diff(estimate(z[z.bank!=b]))[0] for b in z.bank.unique()]
    hw=interval(gaps)
    return [f,g,g-f,g-f-hw,g-f+hw]

def forecast(z,penalty=10,version='rolling'):
    out=[]
    for yr in (2021,2022,2023):
        tr=z[z.train_candidate&(z.year<=yr-2)]
        test=z[z.test&(z.year==yr)].copy()
        if version=='day':tr=tr[tr.dated];test=test[test.dated].copy()
        if version in ['China','exCN']:
            tr=tr[tr.market.eq('China')==(version=='China')]
            test=test[test.market.ne('China')].copy()
        if len(tr)<15 or tr.bank.nunique()<5 or len(test)<4:continue
        f=['R0','F']+([] if version=='no_loans' else ['Loans'])
        b=f+['L','K']
        for label,cols in [('financial',f),('base',b),('A',b+['G']),('U',b+['U'])]:
            mu=tr[cols].mean();scale=tr[cols].std(ddof=0);scale[scale<1e-10]=1
            # Augmented least squares provides an independent numerical implementation.
            xs=(tr[cols]-mu)/scale;xt=(test[cols]-mu)/scale
            mat=np.vstack([xs,sqrt(penalty)*np.eye(len(cols))])
            response=np.r_[tr.post-tr.post.mean(),np.zeros(len(cols))]
            test['pred_'+label]=tr.post.mean()+xt.values@np.linalg.lstsq(mat,response,rcond=None)[0]
        q=test[['bank','post','pred_financial','pred_base','pred_A','pred_U']].copy()
        q.columns='bank actual financial base A U'.split()
        q['target']=yr+2;out.append(q)
    return pd.concat(out,ignore_index=True)

def ranked(x,div=4):
    r=x.sort_values(['target','bank']).copy()
    r=r[r.groupby('target').bank.transform('size')>=4].copy()
    assert not r.duplicated(['bank','target']).any()
    r['k']=r.groupby('target').bank.transform('size').apply(lambda n:ceil(n/div))
    for v in ['A','U','base','financial']:
        r['rank_'+v]=r.sort_values(['target',v,'bank'],ascending=[True,False,True]).groupby('target').cumcount()+1
        r['sel_'+v]=r['rank_'+v]<=r.k
    r['positive']=np.maximum(0,r.actual)
    r['decision']=(r.sel_A.astype(int)*2+r.sel_U.astype(int)).map({0:'neither',1:'enter',2:'exit',3:'both'})
    return r

def metrics(x,div=4):
    r=ranked(x,div)
    a,u=r.sel_A,r.sel_U
    err=(x.U-x.actual).abs()-(x.A-x.actual).abs()
    gaps=[err[x.bank!=k].mean() for k in x.bank.unique()]
    hw=interval(gaps)
    assert a.sum()==u.sum()
    return [len(x),len(r),a.sum(),(a&~u).sum(),r.positive.sum(),*[r.loc[r['sel_'+k],'positive'].sum() for k in ['A','U','base','financial']],err.mean(),err.mean()-hw,err.mean()+hw]

def validate(root,licensed,checks):
    data=root/'data';res=root/'results'
    get=lambda n:pd.read_csv(data/(n+'.csv'),float_precision='round_trip')
    z=get('observations');ref=get('reference_scores');effects=get('reference_effects')
    if licensed:
        sys.path.insert(0,str(root.resolve()))
        from refit import enrich
        z=enrich(z,licensed)
    counts,case,zz=entries(data,z)
    original=pd.read_csv(res/'Table2_and_extensions.csv',index_col=0)
    near(counts[original.columns],original)
    near(case,pd.read_csv(res/'case.csv',index_col=0).loc[case.index])
    assert len(case)==7 and case.A.sum()==case.C.sum()==4 and (case.A&case.C).sum()==1
    print('Topic matches, Table 2, Figures 1 and 2 and the alternative thresholds agree.')
    key=['target','bank']
    if licensed:
        p=z[z.panel]
        groups={'full_panel':p,'lseg_only':p[p.bank_id.notna()],'strict':p[p.panel_dated],
            'outside':p[p.market!='China'],'no_loans':p}
        for a in effects.itertuples():
            h=groups[a.model];assert a.n==len(h) and a.banks==h.bank.nunique()
            near(panel(h,a.model=='no_loans'),[a.A,a.U,a.delta,a.lo,a.hi])
        for v,w in ref.groupby('mode'):
            pred=forecast(z,10,v).set_index(key).sort_index()
            rr=w.set_index(key).sort_index()
            assert pred.index.equals(rr.index)
            near(pred,rr[pred.columns],1e-6)
        print('Table 3, bank-deletion intervals and five forecast designs match the refits.')
    x=ref[ref['mode']=='rolling'].merge(z[z.test].assign(target=lambda h:h.year+2)[['target','bank','market','group','G','U','post']].rename(columns={'U':'combined_count'}),on=key,validate='1:1')
    near(x.actual,x.post)
    r=ranked(x)
    stored=pd.read_csv(res/'ranks.csv').set_index(key).sort_index()
    for col in ['decision','rank_A','rank_U','sel_A','sel_U','k']:
        assert r.set_index(key).sort_index()[col].tolist()==stored[col].tolist()
    assert len(r)==106 and r.bank.nunique()==43
    for yr,g in r.groupby('target'):
        print(yr,'n',len(g),'quota',g.sel_A.sum(),'replaced',sum(g.decision=='exit'),
              'cutoffs',round(g.A[g.sel_A].min(),3),round(g.U[g.sel_U].min(),3))
    only=r[r.sel_A!=r.sel_U];same=only[only.G==only.combined_count]
    assert len(only)==20 and len(same)==6 and same.sel_U.sum()==5
    assert [sum(r.sel_A&(r.A<0)),sum(r.sel_U&(r.U<0))]==[19,25]
    t4=pd.read_csv(res/'Table4.csv',index_col=0)
    for col in t4:
        a=r if col=='pooled' else r[r.target==int(col)]
        mae=[abs(a.actual).mean()]+[abs(a[k]-a.actual).mean() for k in ('financial','base','A','U')]
        near(mae+[mae[-1]-mae[-2]],t4[col])
    t5=pd.read_csv(res/'Table5.csv',index_col=0)
    for name,h in r.groupby('decision'):
        near([len(h),(h.actual>0).sum(),h.positive.sum()],t5.loc[name])
    er=abs(x.U-x.actual)-abs(x.A-x.actual)
    print('Error gains, losses, gap when 2025 excluded',sum(er<0),sum(er>0),round(er[x.target!=2025].mean(),4))
    # Descriptive partition by realized outcome. No new predictors or fits.
    part=x.assign(annual_abs=(x.A-x.actual).abs(),combined_abs=(x.U-x.actual).abs(),gap=er)
    groups=part.groupby(part.actual.gt(0))
    rates=groups[['annual_abs','combined_abs','gap']].mean()
    totals=groups.gap.sum()
    sizes=groups.size()
    near(rates.gap.dot(sizes)/len(x),t4['pooled'].iloc[-1])
    assert sizes.tolist()==[81,25]
    near(rates.values.round(2),[[14.24,13.66,-.58],[32.49,32.47,-.02]])
    assert round(100*totals.iloc[0]/er.sum(),1)==99.0
    print('Table 4, by observed outcome (non-increases first)')
    print(rates.assign(n=sizes,contribution_bp=totals/len(x)).round(6).to_string())
    print('Non-increases as a percentage of the net error reduction',round(100*totals.iloc[0]/er.sum(),4))
    for h in pd.read_csv(res/'capacities.csv').itertuples(index=False,name=None):
        near(metrics(x,int(h[0])),h[1:])
    for a in pd.read_csv(res/'omissions.csv').itertuples():
        v=ranked(x[x[a.field].astype(str)!=str(a.omitted)])
        near(v.positive[v.sel_U].sum()-v.positive[v.sel_A].sum(),a.capture_difference_bp)
    for a in pd.read_csv(res/'stress.csv').itertuples(index=False,name=None):
        g={'outside':x[x.market!='China'],'latest':x[x.group=='latest'],'eight':x[x.group!='initial']}.get(a[0],ref[ref['mode']==a[0]])
        near(metrics(g),a[1:])
    v=ranked(x[x.market!='China'])
    print('Signed mean contrast outside China',v.actual[v.sel_U].mean()-v.actual[v.sel_A].mean())
    uniform=pd.read_csv(res/'uniform_allocation.csv')
    near(np.dot(uniform.total_bp,uniform.probability),sum(h.positive.mean()*h.k.iloc[0] for _,h in r.groupby('target')))
    assert [uniform.loc[uniform.probability.cumsum()>=p,'total_bp'].iloc[0] for p in [.025,.975]]==[23,271]
    print('Tables 4 and 5, Figures 3 and 4, stress tests, omission checks and allocation benchmark agree.')
    if licensed:
        a,b=zz
        c=b.copy();c['K']=a.K
        day=forecast(z,10,'day')
        scenarios={'original':x,'original_2024_25':x[x.target>=2024],
          'original_scores_same_45':x.merge(day[key],on=key,validate='1:1'),'dated_fit_same_45':day,
          'two_passages_counts_only':forecast(c),'two_passages_counts_and_coverage':forecast(b)}
        tab=pd.read_csv(checks).set_index('check')
        for k,g in scenarios.items():
            n,_,slots,sw,total,aa,cc,base,_,gap,lo,hi=metrics(g)
            near([n,slots,sw,total,aa,cc,base,gap,lo,hi],tab.loc[k,['n','slots','replaced','total_bp','annual_bp','combined_bp','base_bp','mae_diff','lo_conditional','hi_conditional']].astype(float))
            print(k,n,slots,sw,aa,cc,round(gap,4))
        print('All six rows of supplementary Table S6 match.')
    return r

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('replication',type=Path)
    p.add_argument('--licensed',type=Path)
    p.add_argument('--checks',type=Path,default=Path(__file__).with_name('checks.csv'))
    o=p.parse_args()
    validate(o.replication,o.licensed,o.checks)
