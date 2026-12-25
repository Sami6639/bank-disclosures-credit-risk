"""Checks for training dates and passage thresholds. No network calls or vendor data export.
Usage: python audit_methods.py /path/to/S2_Replication /path/to/licensed.zip --output output
"""
import argparse
import collections
import importlib
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student


def select(x, divisor=4):
    x=x.sort_values(["target","bank"]).copy()
    assert not x.duplicated(["bank","target"]).any()
    years=x.groupby("target").bank.transform("size")
    assert years.min()>=4
    x["k"]=np.ceil(years/divisor).astype(int)
    for name in ("A","U","base","financial"):
        x["sel_"+name]=x.groupby("target")[name].rank(method="first",ascending=False)<=x.k
    return x


def describe(label, x, divisor=4):
    r=select(x,divisor)
    a,b=r.sel_A,r.sel_U
    assert a.sum()==b.sum()
    inc=r.actual.clip(lower=0)
    err=(r.U-r.actual).abs()-(r.A-r.actual).abs()
    common=inc[a&b].sum()
    entry=inc[b&~a].sum()
    exit_=inc[a&~b].sum()
    assert np.isclose(inc[b].sum()-inc[a].sum(),entry-exit_)
    # Conditional on the fitted forecasts. Delete one bank's test rows at a time.
    omit=np.array([err[r.bank!=bank].mean() for bank in r.bank.unique()])
    half=student.ppf(.975,len(omit)-1)*np.sqrt((len(omit)-1)/len(omit)*np.sum((omit-omit.mean())**2))
    return dict(check=label,years="/".join(map(str,sorted(r.target.unique()))),n=len(r),
        banks=r.bank.nunique(),slots=int(a.sum()),replaced=int((a&~b).sum()),total_bp=inc.sum(),
        common_bp=common,annual_only_bp=exit_,combined_only_bp=entry,
        annual_bp=inc[a].sum(),combined_bp=inc[b].sum(),base_bp=inc[r.sel_base].sum(),
        annual_pct=100*inc[a].sum()/inc.sum(),combined_pct=100*inc[b].sum()/inc.sum(),
        mae_annual=(r.A-r.actual).abs().mean(),mae_combined=(r.U-r.actual).abs().mean(),
        mae_base=(r.base-r.actual).abs().mean(),mae_zero=r.actual.abs().mean(),
        mae_diff=err.mean(),lo_conditional=err.mean()-half,hi_conditional=err.mean()+half)


def second_passage(z, data):
    matrix=pd.read_csv(data/"international_matches.csv").set_index("key")
    topics=[s.split("\t")[0] for s in (data/"terms_en.tsv").read_text(encoding="utf-8").splitlines()]
    new=z.copy()
    assert len(topics)==24
    for threshold in [1,2]:
        hits={k:{c for c in topics if row[c]>=threshold} for k,row in matrix.iterrows()}
        for i,v in z.iterrows():
            a,s,b,u=[hits[v[c]] for c in ["A1","S1","A0","S0"]]
            counts=(len(b-a),len((b|u)-(a|s)),len(b))
            if threshold==1:
                assert counts==(v.G,v.U,v.K)
            else:
                new.loc[i,["G","U","K"]]=counts
    return new


def main(s2, licensed, output):
    data=s2/"data"
    sys.path.insert(0,str(s2.resolve()))
    fit=importlib.import_module("refit")
    src=pd.read_csv(data/"observations.csv",float_precision="round_trip")
    assert not src.duplicated(["bank","year"]).any()
    assert (src.U==src.G-src.M+src.E).all()
    assert np.allclose(src.post,100*(src.R2-src.R1))
    register=pd.read_csv(data/"international_register.csv").set_index("key")
    latest=src[["A1","S1","A0","S0"]].apply(lambda col:col.map(register.date_record))
    assert latest.notna().all().all() and (latest.max(axis=1)==src.limit).all()
    assert (pd.to_datetime(src.limit).dt.year<=src.year+1).all()
    assert (src.panel==(src.groupby("bank").year.transform("size")>=2)).all()
    assert (src.panel_dated==(src.dated&(src.groupby("bank").dated.transform("sum")>=2))).all()
    z=fit.enrich(src,licensed)
    checks=[]
    for y in [2021,2022,2023]:
        tr=z[z.train_candidate&(z.year+2<=y)]
        te=z[z.test&(z.year==y)]
        assert tr.year.max()+2<=y and tr.group.eq("initial").all()
        assert (tr[["src0","src1","src2"]].stack().str[-3:-1].astype(int)+2000<=y).all()
        assert (te.src0.str[-3:-1].astype(int)+2000==te.year).all()
        assert not set(zip(te.bank,te.year))&set(zip(tr.bank,tr.year))
        checks.append(dict(target=y+2,train=len(tr),train_banks=tr.bank.nunique(),test=len(te),
            test_banks_unseen=int((~te.bank.isin(tr.bank)).sum()),dated_train=int(tr.dated.sum()),
            dated_test_candidates=int(te.dated.sum()),dated_scored=int(te.dated.sum()) if tr.dated.sum()>=15
            and tr.loc[tr.dated,"bank"].nunique()>=5 and te.dated.sum()>=4 else 0))
    effects=pd.read_csv(data/"reference_effects.csv")
    fit.effects(z,effects)
    ref=pd.read_csv(data/"reference_scores.csv",float_precision="round_trip")
    fitted={}
    keys=["target","bank"]
    for name,rows in ref.groupby("mode"):
        x=fit.forecast(z,name,10)
        old=rows.set_index(keys).sort_index()
        now=x.set_index(keys).sort_index()
        cols=["actual","A","U","base","financial"]
        assert old.index.equals(now.index) and np.allclose(old[cols],now[cols],rtol=0,atol=1e-6)
        fitted[name]=x
    main=fitted["rolling"]
    daily=fitted["day"]
    same=main.merge(daily[keys],on=keys,how="inner",validate="1:1")
    assert len(same)==len(daily)==45
    assert set(daily.target)=={2024,2025}
    trials=[describe("original",main),describe("original_2024_25",main[main.target>=2024]),
        describe("original_scores_same_45",same),describe("dated_fit_same_45",daily),
        describe("exclude_loan_control",fitted["no_loans"]),describe("quota_fifth",main,5),
        describe("quota_third",main,3)]
    for pen in (1,100):
        trials.append(describe("penalty_"+str(pen),fit.forecast(z,"rolling",pen)))
    # Two formulations separate the entry-count threshold from the coverage control.
    alt=second_passage(z,data)
    only=alt.copy()
    only["K"]=z.K
    for label,d in [("two_passages_counts_only",only),("two_passages_counts_and_coverage",alt)]:
        x=fit.forecast(d,"rolling",10)
        assert main[keys].equals(x[keys])
        trials.append(describe(label,x))
    # A forward test of the mechanical time filters, not a check of vendor release dates.
    for yr in (2023,2024,2025):
        u=main[main.target==yr]
        trials.append(describe("year_"+str(yr),u))
    output.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(checks).to_csv(output/"windows.csv",index=False)
    pd.DataFrame(trials).to_csv(output/"checks.csv",index=False,float_format="%.9f")
    print("All original refits matched. Exploratory comparisons saved.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("replication_directory",type=Path)
    p.add_argument("licensed_input",type=Path)
    p.add_argument("--output",type=Path,default=Path("method_checks"))
    a=p.parse_args()
    main(a.replication_directory,a.licensed_input,a.output)
