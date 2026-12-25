def draw(case,t2,r,m,mae,figdir):
    import numpy as np
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False,'axes.spines.bottom':False,'ytick.major.size':0,'xtick.major.size':0,'pdf.fonttype':42,'text.color':'#172D40','axes.labelcolor':'#213C50','xtick.color':'#465965','ytick.color':'#213C50'})
    ink='#172D40'; blue='#215B8C';teal='#00776C';orange='#AD501B'; light='#D5DFE3';grey='#506473'
    def save(fig,n):
        for fmt in ['png','pdf']:
            fig.savefig(figdir/f'Figure_{n}.{fmt}',metadata={'Creator':'Matplotlib','CreationDate':None} if fmt=='pdf' else {},dpi=360,facecolor='white',bbox_inches='tight',pad_inches=.11)
        plt.close(fig)
    def sign(x):
        return ('+' if x>0 else '−' if x<0 else '')+str(abs(round(x)))
    fig,ax=plt.subplots(figsize=(8.8,4.05));ax.set(xlim=(0,10.6),ylim=(-.75,8.52));ax.axis('off')
    cmap=[('EC2','Climate risk'),('SO1','Community support'),('SO4','Employee training'),('LA9','Equality and entrepreneurship'),('EC6','Local employment'),('EN13','Habitat impacts'),('EN14','Biodiversity risk')]
    xs=[4.35,5.57,6.85,8.07,9.16,10.18]
    for j,(start,end,lab) in enumerate([(3.84,6.12,'2023 reports'),(6.31,8.63,'2024 reports'),(8.79,10.58,'New in 2024')]):
        ax.text((start+end)/2,8.13,lab,fontsize=10.4,fontweight='bold',ha='center',va='center')
        ax.plot([start,end],[7.74,7.74],color=ink,lw=1.1)
    for j,k in enumerate(['Annual','Integrated','Annual','Integrated','Annual','Combined']):
        ax.text(xs[j],7.18,k,va='center',ha='center',fontsize=8.8,color=blue if j==4 else teal if j==5 else grey,fontweight='bold' if j>3 else 'normal')
    ax.text(.06,7.18,'Topic',fontweight='bold',va='center')
    for n,(code,desc) in enumerate(cmap):
        y=6.22-n*.92
        if n==3:ax.add_patch(Rectangle((0,y-.46),10.59,.92,fc='#E8F3F1',ec='none',zorder=-1))
        ax.hlines(y+.46,0,10.59,color=light,lw=.62)
        ax.text(.06,y,desc,va='center',fontsize=9.5)
        for j,val in enumerate(case.loc[code]):
            if j<4:
                ax.scatter(xs[j],y,s=58,marker='o',fc=ink if val else 'white',ec=ink if val else '#92A4AE',lw=1)
            elif val:
                ax.text(xs[j],y,'Yes',color=[blue,teal][j-4],fontsize=10,fontweight='bold',ha='center',va='center')
            else:ax.text(xs[j],y,'–',ha='center',va='center',color='#687C86')
    ax.hlines(.24,0,10.59,color=ink,lw=.8)
    for x,k,label in [(0.15,1,'Topic detected'),(2.64,0,'No match')]:
        ax.scatter(x,-.30,s=47,fc=ink if k else 'white',ec=ink if k else '#92A4AE',lw=1)
        ax.text(x+.18,-.3,label,va='center',fontsize=9,color=grey)
    ax.text(8.59,-.30,'Entries',va='center',ha='right',fontsize=9,fontweight='bold')
    for j,c in enumerate(['A','C']):
        ax.text(xs[4+j],-.30,str(case[c].sum()),va='center',ha='center',color=[blue,teal][j],fontweight='bold')
    save(fig,1)
    
    fig,ax=plt.subplots(figsize=(8.75,3.42)); ax.set_xlim(-86,60);ax.set_ylim(-.52,2.95)
    ax.axvline(0,color=ink,lw=.8)
    for y,k in zip([2,1,0],['Labels stable','Labels changed','Türkiye']):
        a1=t2.loc['removed',k];b1=t2.loc['gained',k];gap=b1-a1
        ax.barh(y,-a1,height=.48,color=blue)
        ax.barh(y,b1,height=.48,color=teal)
        ax.text(-a1/2,y,sign(-a1),ha='center',va='center',color='white',fontweight='bold')
        ax.text(b1/2,y,sign(b1),ha='center',va='center',color='white',fontweight='bold')
        ax.text(75,y,sign(gap),ha='center',va='center',fontweight='bold',color=ink,clip_on=False)
    ax.set_xlim(-110,88)
    ax.text(-55,2.65,'Already in prior supplement',color=blue,ha='center',va='center',fontweight='bold',fontsize=9)
    ax.text(30,2.65,'Current supplement only',color=teal,ha='center',va='center',fontweight='bold',fontsize=9)
    ax.text(75,2.65,'Net',color=ink,ha='center',va='center',fontweight='bold',fontsize=9)
    ax.axhline(.5,c=light,lw=.9);ax.vlines(65,-.35,2.85,color=light,lw=.9)
    ax.set_yticks([2,1,0],['Unchanged labels\n17 comparisons','Changed labels\n8 comparisons','Full sample\n25 comparisons'])
    ax.set_xticks([-100,-75,-50,-25,0,25,50]);ax.tick_params(axis='x',labelsize=9);ax.tick_params(axis='y',labelsize=9.3)
    ax.set_xlabel('Change in the number of topic entries',labelpad=7,fontsize=9.5)
    save(fig,2)
    
    names={'NLB':'NLB','TFC':'Truist','UOB':'United Overseas','CMS':'China Minsheng','TWB':'Taiwan Business','SJ':'Shengjing','CIT':'China CITIC','CHB':'Chang Hwa','FITB':'Fifth Third','NBK':'National Bank of Kuwait','PNC':'PNC','QDB':'Bank of Qingdao','BCQ':'Bank of Chongqing','UBT':'Union Bank of Taiwan','JSB':'Jinshang','JXB':'Jiangxi','CEB':'China Everbright','BTJ':'Bank of Tianjin','CBH':'China Bohai'}

    # The two sides are sorted separately. They are not matched pairs.
    fig,ax=plt.subplots(figsize=(9.1,5.55))
    ax.set_xlim(0,100);ax.set_ylim(-1.6,13.8);ax.axis('off')
    def txt(x,y,t,col=ink,sz=10,b=False,align='left'):
        ax.text(x,y,t,color=col,fontsize=sz,fontweight='bold' if b else 'normal',ha=align,va='center')
    for x,y in [(0,12.55),(0,7.82),(0,4.13),(0,.44)]:
        ax.hlines(y,x,100,color=light if y!=12.55 else ink,lw=.75)
    for y,year in [(10.1,2023),(6,2024),(2.3,2025)]:
        txt(.1,y,str(year),grey,10,True)
    ax.vlines(52.8,.44,13.55,color=light,lw=.8)
    for j,(dec,label,col) in enumerate([('exit','Annual model only',blue),('enter','Combined model only',teal)]):
        x=6.2+47.5*j
        txt(x+22.5,13.25,label,col,11.5,True,'center')
        left=x+19.9;right=x+41.3
        zero=left+60/85*(right-left)
        ax.vlines(zero,.68,12.38,color='#567180',lw=.7)
        for yr,ystart in [(2023,11.77),(2024,7.12),(2025,3.43)]:
            g=r.loc[(r.decision==dec)&(r.target==yr)].sort_values(['actual','bank'],ascending=[False,True])
            for pos,u in enumerate(g.itertuples()):
                y=ystart-1.06*pos
                pt=zero+u.actual*(right-left)/85
                desc=names[u.bank]
                txt(x,y,desc,ink,9.2)
                same=u.G==u.combined_count
                ax.hlines(y,zero,pt,color=col,lw=2.2,zorder=1)
                ax.scatter(pt,y,s=40,fc='white' if same else col,ec=col,lw=1.55 if same else .75,zorder=3)
                txt(pt+(1.02 if u.actual>=0 else -1.02),y,sign(u.actual),ink,9.3,True,'left' if u.actual>=0 else 'right')
        txt(zero,.01,'0',grey,8.6,False,'center')
    for x,fc,lab in [(.8,ink,'Entry count changed'),(30.7,'white','Entry count unchanged')]:
        ax.scatter(x,-.99,s=37,fc=fc,ec=ink,lw=1.3)
        txt(x+1.4,-.99,lab,grey,9.15)
    txt(99.9,-.99,'Change in NPL ratio (basis points)',grey,9.15,False,'right')
    save(fig,3)

    fig=plt.figure(figsize=(9.15,3.29))
    fig.text(.018,.92,'Forecast model',ha='left',va='center',weight='bold',fontsize=11)
    fig.text(.335,.92,'Forecast error',ha='center',va='center',weight='bold',fontsize=11)
    fig.text(.729,.92,'Share of increases captured',ha='center',va='center',weight='bold',fontsize=11)
    fig.lines.extend([Line2D([.015,.207],[.854,.854],lw=1,color=ink,transform=fig.transFigure),
                      Line2D([.218,.446],[.854,.854],lw=1,color=ink,transform=fig.transFigure),
                      Line2D([.46,.997],[.854,.854],lw=1,color=ink,transform=fig.transFigure)])
    values=[('A','Annual count',blue),('U','Combined count',teal),('base','No entry count',grey)]
    rows=[.634,.458,.282]
    for j,(key,label,col) in enumerate(values):
        fig.text(.017,rows[j],label,va='center',ha='left',color=col,size=10.4,weight='bold')
    fig.text(.335,.781,'Mean absolute error',ha='center',va='center',color=grey,fontsize=9.6)
    fig.text(.335,.719,'106 forecasts',ha='center',va='center',color=grey,fontsize=9.2)
    for l,(left,width,title,row) in enumerate([(.223,.228,None,None),(.467,.166,'Top fifth',0),(.65,.166,'Top quarter',1),(.833,.166,'Top third',2)]):
        center=left+width/2
        if title:
            fig.text(center,.781,title,va='center',ha='center',fontsize=9.8,color=ink,weight='bold' if row==1 else 'normal')
            fig.text(center,.719,str(int(m.iloc[row].slots))+' places',va='center',ha='center',fontsize=9.2,color=grey)
        ax=fig.add_axes([left,.193,width,.529]);ax.set_xlim(0,27 if l==0 else 62);ax.set_ylim(-.5,2.5);ax.axis('off')
        ax.vlines(0,-.42,2.41,lw=1.05,color=light)
        for j,(key,lab,col) in enumerate(values):
            v=(mae.loc[key,'pooled'] if not l else 100*m.iloc[row]['sumpos_'+key]/m.iloc[row]['all_increase'])
            ax.barh(2-j,v,height=.41,color=col)
            ax.text(v+(.48 if not l else 1.0),2-j,f'{v:.2f}' if not l else f'{v:.1f}%',color=ink,va='center',ha='left',fontsize=9.1,fontweight='bold')
    fig.lines.extend([Line2D([.015,.997],[.175,.175],lw=.75,color=light,transform=fig.transFigure)])
    fig.text(.335,.1,'Basis points  ·  Lower is better',color=grey,size=9.3,va='center',ha='center')
    fig.text(.731,.1,'Percent of 484 basis points  ·  Higher is better',color=grey,size=9.3,va='center',ha='center')
    save(fig,4)

if __name__=='__main__':
    import pandas as pd
    from pathlib import Path
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('results',type=Path,help='Folder of aggregate files from the S2 reproduction')
    p.add_argument('--out',type=Path,default=Path('figures'))
    o=p.parse_args();o.out.mkdir(exist_ok=True,parents=True)
    def read(f,idx=None):
        return pd.read_csv(o.results/(f+'.csv'),index_col=idx)
    draw(read('case',0),read('Table2_and_extensions',0),read('ranks'),read('capacities'),read('Table4',0),o.out)
