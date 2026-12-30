"""Render the five main figures and supplementary plots from task-level traces and tabulated counts."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Patch
root=Path(__file__).resolve().parents[1]
res=root/'results';plots=root/'figures';plots.mkdir(exist_ok=True)
ink='#142c40'; navy='#264f71'; blue='#19669b';teal='#007976';orange='#ca5a14';red='#b93234';warm='#f6d5bd';pale='#e0e9ef';gray='#53677a';purple='#765192'
mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Liberation Sans','Arial','DejaVu Sans'],'font.size':9,'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':gray,'xtick.color':ink,'ytick.color':ink,'xtick.labelsize':8.6,'ytick.labelsize':8.6,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'axes.titlesize':10.2,'axes.titleweight':'bold','axes.titlepad':7,'xtick.major.size':2.8,'ytick.major.size':2.8,'legend.fontsize':8.8,'mathtext.fontset':'dejavusans','pdf.fonttype':42,'ps.fonttype':42})
tr=pd.read_csv(res/'examples'/'trace_index.csv',dtype=str,keep_default_na=False)
tr['t']=tr.t.astype(int)
def rows(name,policy):
    return tr[(tr.case==name)&(tr.policy==policy)].set_index('t')
def save(fig,k):
    for typ,kw in [('png',dict(dpi=500)),('pdf',dict(metadata={'Creator':'Matplotlib','CreationDate':None,'ModDate':None}))]:
        fig.savefig(plots/f'Figure{k}.{typ}',facecolor='white',**kw)
    plt.close(fig)
def ttl(ax,letter,s):
    ax.set_title(letter+'    '+s,loc='left',pad=8)
def clean(ax):
    ax.grid(axis='y',color=pale,lw=.65)
    ax.set_axisbelow(True)
def trace(ax,name,policy,labels,first,last,every=1,color=teal):
    d=rows(name,policy)
    for t in range(first,last+1):
        chosen=set(d.loc[t,'run_by_priority'].split());ready=set(d.loc[t,'active'].split())
        for i in range(len(labels)):
            bg=color if str(i+1) in chosen else (pale if str(i+1) in ready else '#ffffff')
            ax.add_patch(Rectangle((t-.49,i-.46),.98,.92,facecolor=bg,edgecolor='#ffffff',lw=.55))
    ax.set(xlim=(first-.5,last+.5),ylim=(len(labels)-.5,-.5))
    ax.set_xticks(np.arange(first,last+1,every))
    ax.set_yticks(range(len(labels)),labels)
    ax.tick_params(length=0)
    for spine in ax.spines.values():spine.set_visible(False)
    ax.set_xlabel('Slot start, t',labelpad=4)
def slotlegend(fig,y):
    fig.legend(handles=[Patch(fc=teal,label='Running'),Patch(fc=pale,label='Ready, waiting'),Patch(fc='white',ec=gray,lw=.6,label='Job completed')],loc='center',bbox_to_anchor=(.54,y),ncol=3,frameon=False,handlelength=1.25)
def fig1():
    h=4.95
    q=3.8/h
    f=plt.figure(figsize=(6.55,h))
    # Schematic only, with m = 3. Identical disjoint boxes denote processor slots.
    f.text(.025,.955,'a    Two constraints on a single slot with three processors',fontsize=10.2,weight='bold')
    panel=f.add_axes([.02,.771,.96,.162])
    panel.set(xlim=(0,100),ylim=(0,10));panel.axis('off')
    panel.plot([50,50],[1,9],color='#bbcbd4',lw=.8)
    for start,left in [(0,True),(51,False)]:
        centre=start+24.5
        panel.text(centre,8.35,'Fewer than m ready jobs' if left else 'More than m zero-laxity jobs',
                   ha='center',va='center',fontsize=9.4,color=navy,weight='bold')
        for j in range(3 if left else 4):
            px=centre+10.7*(j-(1 if left else 1.5))
            run=j<(2 if left else 3)
            edge=teal if run else (gray if left else red)
            panel.add_patch(Rectangle((px-4.9,3.54),9.8,3.14,fc=teal if run else 'white',ec=edge,
                                      lw=1.05,ls='-' if run or left else '--'))
            panel.text(px,5.08,'Runs' if run else ('Idle' if left else 'Waits'),fontsize=8.6,
                       color='white' if run else edge,weight='bold',ha='center',va='center')
        panel.text(centre,1.52,'One processor is idle.' if left else 'One job can no longer finish on time.',
                   ha='center',va='center',fontsize=9.05)
    a=f.add_axes([.174,.626*q,.78,.26*q])
    trace(a,'idle_240','LTS',['1  (14, 20)','2  (22, 48)','3  (11, 12)','4  (11, 12)'],0,11)
    ttl(a,'b','Early completion in the first twelve slots')
    a.add_patch(Rectangle((10.51,1.52),.98,1.96,fc='none',ec=orange,lw=1.5,clip_on=False))
    slotlegend(f,.452*q)
    b=f.add_axes([.174,.13*q,.78,.208*q])
    ttl(b,'c','Cumulative idle processor time')
    x=rows('idle_240','LTS').idle_processors.astype(int).to_numpy()
    y=np.r_[0,np.cumsum(x)];t=np.arange(len(y))
    b.step(t,y,where='post',color=blue,lw=1.9,zorder=3)
    b.axhline(2,color=orange,lw=1.3,ls='--')
    b.text(42,2.18,'Slack = 2',color=orange,fontsize=8.5)
    for tt in np.where(x>0)[0]+1:
        b.scatter(tt,y[tt],color=blue,s=16,zorder=6)
        b.annotate(str(tt),(tt,y[tt]),xytext=(-4,5 if tt<200 else -13),textcoords='offset points',ha='right' if tt>200 else 'center',fontsize=8)
    b.set(xlim=(0,240),ylim=(-.14,3.4),xticks=[0,40,80,120,160,200,240],yticks=[0,1,2,3],ylabel='Idle units',xlabel='Elapsed time')
    clean(b);save(f,1)
def fig2():
    f=plt.figure(figsize=(6.55,3.35))
    a=f.add_axes([.09,.205,.356,.63])
    ttl(a,'a','Priority of a waiting B job')
    t=np.arange(5)
    a.plot(t,(9+8*t)/81,'o-',color=teal,lw=1.6,ms=4.5)
    a.axhline(.5,ls='--',color=orange,lw=1.35)
    a.text(.04,.53,'New A job: 1/2',color=orange,fontsize=8.4)
    a.annotate('41/81',(4,41/81),xytext=(2.65,.605),arrowprops=dict(arrowstyle='->',lw=.75,color=ink),fontsize=8.6)
    a.text(.10,.295,'Waiting B job',color=teal,fontsize=8.3)
    a.set(xlim=(-.13,4.27),ylim=(0,.675),xticks=t,yticks=[0,.2,.4,.6],xlabel='Slot start, t',ylabel='Base priority');clean(a)
    b=f.add_axes([.566,.205,.41,.63])
    ttl(b,'b','Four processors, six slots')
    d=rows('below97_m4','LTS')
    for t,row in d.iterrows():
        sel=list(map(int,row.run_by_priority.split()))
        na=sum(i<=6 for i in sel)
        for k in range(4):
            isA=k<na
            b.add_patch(Rectangle((t-.465,3-k-.46),.93,.92,fc=orange if isA else teal))
            b.text(t,3-k,'A' if isA else 'B',color='white',weight='bold',ha='center',va='center',fontsize=9.4)
    b.set(xlim=(-.5,5.5),ylim=(-.55,4.25),xticks=range(6),yticks=[],xlabel='Slot start, t')
    b.text(2.5,3.88,'Slot 5 requires five A jobs',fontsize=8.5,ha='center',color=red)
    for spine in b.spines.values():spine.set_visible(False)
    b.tick_params(length=0)
    f.text(.52,.018,'A: six tasks (1, 2)                        B: seven tasks (1, 9)',fontsize=9.2,ha='center',color=ink,weight='bold')
    save(f,2)
def fig3():
    f=plt.figure(figsize=(6.55,3.55))
    for j,(policy,y,title) in enumerate([('LTS',.635,'LTS retains task 5 at t = 20'),('LTS+cap',.199,'Demotion gives its slot to task 3')]):
        a=f.add_axes([.155,y,.818,.261])
        trace(a,'cap_hurts',policy,['1  (7, 8)','2  (7, 8)','3  (20, 30)','4  (38, 60)','5  (38, 40)'],17,41,2)
        ttl(a,'ab'[j],title)
        if not j:a.set_xlabel('')
        a.set_xticks([17,20,23,26,29,32,35,37,39,41])
        for tt,col in [(20,navy),(39,orange)]:
            a.add_patch(Rectangle((tt-.515,-.55),1.03,5.1,fc='none',ec=col,lw=1.45,clip_on=False))
            a.get_xticklabels()[list(a.get_xticks()).index(tt)].set_color(col)
        if j:a.text(39,-1.03,'One idle unit',fontsize=8.2,ha='center',color=orange)
    slotlegend(f,.035)
    save(f,3)

def fig4():
    d=pd.read_csv(res/'original_wilson.csv')
    f,axs=plt.subplots(1,3,figsize=(6.55,3.00),sharey=True)
    f.subplots_adjust(left=.133,bottom=.245,top=.81,right=.986,wspace=.115)
    name=['GEDF','EDZL','LTS','LTS_cap','PD2'];lbl=['GEDF','EDZL','LTS','LTS+cap','PD²']
    cc=[gray,purple,blue,orange,teal];markers=['s','^','o','D','v']
    for i,(m,a) in enumerate(zip([2,4,8],axs)):
        group=d[d.m==m]
        ttl(a,'abc'[i],f'm = {m}')
        a.set_yscale('log')
        a.axhspan(.00019,.00085,color='#f2f5f8')
        for j,key in enumerate(name):
            x=np.arange(5)+(j-2)*.135
            y=group[key+'_percent'].values
            good=y>0
            lo=group[key+'_low95_percent'].values
            hi=group[key+'_high95_percent'].values
            a.errorbar(x[good],y[good],yerr=[y[good]-lo[good],hi[good]-y[good]],color=cc[j],fmt=markers[j],lw=.95,ms=3.8,capsize=1.6,mew=.75)
            a.plot(x[~good],np.full((~good).sum(),.00040),marker=markers[j],ms=3.6,mew=.8,ls='',mfc='white',mec=cc[j])
        a.set(xlim=(-.48,4.48),ylim=(.00020,202),xticks=range(5),xticklabels=list('ABCDE'),yticks=[.00040,.01,.1,1,10,100],yticklabels=['0','0.01','0.1','1','10','100'])
        a.minorticks_off();clean(a)
        a.tick_params(axis='x',length=0)
        if i==0:a.set_ylabel('Task sets with a failure (%)')
    f.text(.558,.122,'Normalized utilization band',ha='center',fontsize=9.0)
    f.legend([Line2D([],[],color=c,marker=mk,ms=5,linestyle='none') for c,mk in zip(cc,markers)],lbl,loc='lower center',bbox_to_anchor=(.54,.00),ncol=5,frameon=False,handlelength=1,handletextpad=.3,columnspacing=1.4)
    save(f,4)
def fig5(k=5,cohort=3):
    d=pd.read_csv((res if k=="S2" else res/"survey")/'overhead.csv')
    f,axs=plt.subplots(2,3,figsize=(6.55,4.26),sharey='row')
    f.subplots_adjust(left=.11,bottom=.217,top=.88,right=.987,wspace=.136,hspace=.46)
    keys=['lts','cap','pd2'];colors=[blue,orange,teal];markers=['o','s','^'];lines=['-','--',':']
    if cohort==4:
        keys.append('edzl');colors.append(purple);markers.append('D');lines.append('-.')
    for j,key in enumerate(('pre','mig')):
        for i,m in enumerate((2,4,8)):
            a=axs[j,i]
            ttl(a,'abcdef'[j*3+i],f'm = {m}')
            for h,p in enumerate(keys):
                w=d[(d.metric==key)&(d.m==m)&(d.policy==p)&(d.cohort==cohort)]
                if cohort==4:w=w.where(w.n>=200)
                a.plot(np.arange(5)+(h-1)*.059,w['mean'],color=colors[h],marker=markers[h],ms=3.7,ls=lines[h],lw=1.35,mfc='white' if h==1 else colors[h],mew=1.)
            a.set(xticks=range(5),xticklabels=list('ABCDE'),xlim=(-.31,4.31))
            if j:
                if cohort==4:a.set(ylim=(0,.453),yticks=[0,.1,.2,.3,.4])
                else:a.set(ylim=(.19,.535),yticks=[.20,.30,.40,.50])
            else:
                if cohort==4:a.set(ylim=(0,2.1),yticks=[0,.5,1,1.5,2])
                elif k==5:a.set(ylim=(.30,2.12),yticks=[.5,1,1.5,2])
                else:a.set(ylim=(.36,2.52),yticks=[.5,1,1.5,2,2.5])
            clean(a)
            if i==0:a.set_ylabel(('Preemptions / job','Migrations / job')[j])
    f.text(.55,.103,'Normalized utilization band',ha='center',fontsize=9)
    f.legend([Line2D([],[],color=c,ls=l,marker=k,mfc='white' if i==1 else c,lw=1.35,ms=4) for i,(c,k,l) in enumerate(zip(colors,markers,lines))],['LTS','LTS+cap','PD²','EDZL'][:cohort],ncol=cohort,loc='lower center',frameon=False,bbox_to_anchor=(.55,.00))
    save(f,k)
if __name__=='__main__':
    fig1();fig2();fig3();fig4();fig5();fig5("S1",4);fig5("S2")

