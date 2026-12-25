"""Create the article versions of the tables and artwork in results/article."""
import numpy as np
import pandas as pd
from figures import draw

def export(root, x, checks):
    dest=root/'results'/'article'
    dest.mkdir(parents=True,exist_ok=True)
    def read(f,index=0):
        return pd.read_csv(root/'results'/(f+'.csv'),index_col=index)
    def dump(tab,name):
        tab.to_csv(dest/(name+'.csv'),float_format='%.9f',encoding='utf-8-sig')
    t=read('Table2_and_extensions')
    v=t[['Türkiye','Labels stable','International']].copy()
    def ratio(n,d):
        return n.astype(str)+' / '+d.astype(str)
    a=pd.DataFrame([ratio(v.loc['different'],v.loc['pairs']),ratio(v.loc['equal_different'],v.loc['equal']),ratio(v.loc['equal_different'],v.loc['equal']-v.loc['both_empty'])],index=['different lists','at equal counts','at equal positive counts'])
    dump(pd.concat([a,v.loc['main removed common gained combined union'.split()]]),'Table_2')
    t3=read('Table3_and_extensions').loc[['full_panel','lseg_only','strict','outside','no_loans']]
    dump(t3,'Table_3')
    m=read('Table4')
    m.loc['forecasts']=[(x.target==int(i)).sum() if i!='pooled' else len(x) for i in m.columns]
    dump(m,'Table_4a')
    g=x.assign(Annual=abs(x.A-x.actual),Combined=abs(x.U-x.actual)).groupby(x.actual.gt(0))
    n=g.size()
    sub=g[['Annual','Combined']].mean()
    sub['gap']=sub.Combined-sub.Annual
    sub['contribution_bp']=sub.gap*n/len(x)
    sub['net_reduction_pct']=100*sub.contribution_bp/m.at['gap','pooled']
    sub.insert(0,'n',n)
    sub.index=['No increase','Increase']
    np.testing.assert_allclose(sub.contribution_bp.sum(),m.at['gap','pooled'],atol=1e-8)
    dump(sub,'Table_4b')
    base=read('Table5').loc[['both','exit','enter','neither']]
    base.loc['all']=base.sum()
    base.loc['Annual list']=base.loc['both']+base.loc['exit']
    base.loc['Combined list']=base.loc['both']+base.loc['enter']
    base['pct']=100*base.bp/base.at['all','bp']
    np.testing.assert_array_equal(base.iloc[-2:,:3],[[27,11,159],[27,8,116]])
    dump(base,'Table_5')
    sn=['original','original_2024_25','original_scores_same_45','dated_fit_same_45','two_passages_counts_only','two_passages_counts_and_coverage']
    s6=pd.read_csv(checks,index_col=0).loc[sn,['n','slots','replaced','mae_diff','annual_bp','combined_bp','total_bp']]
    dump(s6,'Table_S6')
    draw(read('case'),t,read('ranks',None),read('capacities',None),read('Table4'),dest)
    dump(read('Table1'),'Table_1')
