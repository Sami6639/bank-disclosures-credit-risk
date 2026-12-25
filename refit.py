"""Refit from licensed controls. Never export those controls."""
from pathlib import Path
import pandas as pd,numpy as np,zipfile,io
from scipy.stats import t
root=Path(__file__).resolve().parent/'data'
def enrich(d,path):
    if str(path).endswith('.parquet'): r=pd.read_parquet(path)
    else:
        with zipfile.ZipFile(path) as f:
            member=next(x for x in f.namelist() if x.endswith('Global_Banking_Final_Parquet.zip'))
            with zipfile.ZipFile(io.BytesIO(f.read(member))) as g:
                r=pd.read_parquet(io.BytesIO(g.read('Global_Banking_Integrated_Annual.parquet')))
    r=r[(r.period_end.dt.strftime('%m%d')=='1231')&(r.period_end.dt.year==r.fiscal_year)]
    # Keep the private crosswalk alongside the local licensed input.
    key_path=Path(path).resolve().parent/'matching_keys.csv'
    if not key_path.exists():
        raise FileNotFoundError("Place matching_keys.csv beside the licensed input. See README.md for the template.")
    ids=pd.read_csv(key_path,dtype=str,usecols=['bank','bank_id'])
    expected=set(pd.read_csv(root/'matching_keys_template.csv').bank)
    if (set(ids.bank)!=expected or ids.bank.duplicated().any() or ids.bank_id.isna().any() or ids.bank_id.duplicated().any()):
        raise ValueError("A unique private bank_id is required for each bank in matching_keys_template.csv.")
    z=d.merge(ids,on='bank',how='left',validate='m:1').merge(r.rename(columns={'fiscal_year':'year'})[['bank_id','year','total_assets','gross_loans','net_loans','total_equity']],on=['bank_id','year'],how='left',validate='m:1')
    q=z[z.panel&z.bank_id.notna()]
    print('Gross field below net in panel:',int((q.gross_loans<q.net_loans).sum()),'of',len(q))
    z['F']=100*z.total_equity/z.total_assets
    z['Loans']=100*z.gross_loans/z.total_assets
    man=pd.read_csv(root/'public_accounts.csv').pivot(index=['bank','year'],columns='metric',values='value')
    for i,r in z[z.bank_id.isna()].iterrows():
        b=man.loc[r.bank,r.year]
        z.loc[i,['F','Loans']]=[100*b.equity/b.assets,100*b.loans/b.assets]
    assert np.isfinite(z[['F','Loans']]).all().all()
    return z
def effects(z,ref):
    ans=[]
    for row in ref.itertuples():
        h=z[z.panel]
        if row.model=='lseg_only': h=h[h.bank_id.notna()]
        if row.model=='outside': h=h[h.market.ne('China')]
        if row.model=='strict': h=h[h.panel_dated]
        def fit(g):
            cols=['F','K','L']+([] if row.model=='no_loans' else ['Loans'])
            x=np.column_stack([pd.get_dummies(g.bank,dtype=float),pd.get_dummies(g.year,dtype=float),g[cols]])
            y=g[['post','G','U']].to_numpy(float)
            v=y-x@np.linalg.lstsq(x,y,rcond=None)[0]
            a,b=v[:,0]@v[:,1:]/(v[:,1:]**2).sum(0)
            return a,b,b-a
        a,b,gap=fit(h)
        omit=[fit(h[h.bank!=i])[2] for i in h.bank.unique()]
        n=len(omit)
        w=t.ppf(.975,n-1)*np.sqrt(n-1)*np.std(omit)
        assert len(h)==row.n and n==row.banks
        assert np.allclose([a,b,gap,gap-w,gap+w],[row.A,row.U,row.delta,row.lo,row.hi],atol=2e-6,rtol=0)
        ans.append([row.model,len(h),n,a,b,gap,gap-w,gap+w])
    return pd.DataFrame(ans,columns=ref.columns)
def forecast(z,mode,penalty):
    ans=[]
    for yr in [2021,2022,2023]:
        g=z[z.train_candidate & (z.year+2<=yr)]
        v=z[z.test & (z.year==yr)].copy()
        if mode=='day':g=g[g.dated];v=v[v.dated]
        if mode=='China':g=g[g.market=='China'];v=v[v.market!='China']
        if mode=='exCN':g=g[g.market!='China'];v=v[v.market!='China']
        if len(g)<15 or g.bank.nunique()<5 or len(v)<4:continue
        assert g[['src0','src1','src2']].stack().str[-3:-1].astype(int).max()+2000<=yr
        assert (v.src0.str[-3:-1].astype(int)+2000<=yr).all()
        assert g.group.eq('initial').all()
        v=v.assign(actual=v.post,target=yr+2)
        fin=['R0','F']+([] if mode=='no_loans' else ['Loans'])
        b=fin+['L','K']
        for k,cols in [('financial',fin),('base',b),('A',b+['G']),('U',b+['U'])]:
            x=g[cols].to_numpy(float); y=g.post.to_numpy(float); a=v[cols].to_numpy(float)
            mu=x.mean(0);s=x.std(0);s[s<1e-10]=1
            x=(x-mu)/s;a=(a-mu)/s
            beta=np.linalg.solve(x.T@x+penalty*np.eye(len(cols)),x.T@(y-y.mean()))
            v[k]=y.mean()+a@beta
        ans.append(v[['target','bank','actual','financial','base','A','U']].assign(mode=mode))
    return pd.concat(ans)
