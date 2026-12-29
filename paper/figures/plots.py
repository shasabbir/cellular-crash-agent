"""Generate both vector plots from the supplied CSV files. Python 3 + matplotlib."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
base=Path(__file__).resolve().parent
mpl.rcParams.update({'pdf.fonttype':42,'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.5,'axes.edgecolor':'#607484','axes.labelcolor':'#182c3a','xtick.major.size':2,'ytick.major.size':2,'xtick.labelsize':7,'ytick.labelsize':7})
def data(name):
    with (base/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def save(fig,name):
    fig.savefig(base/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
navy,red,green='#183E69','#BC4718','#007769'
t=data('trajectory')
fig,axes=plt.subplots(2,3,figsize=(7.08,3.35),sharex=True,sharey=True)
fig.subplots_adjust(left=.096,right=.974,bottom=.18,top=.815,wspace=.14,hspace=.15)
for j,f in enumerate(['backhaul','cascade','compound']):
    for i,v in enumerate(['critical','ordinary']):
        ax=axes[i,j]
        if i==0:ax.set_title(['Backhaul','Cascade','Compound'][j],fontsize=9,weight='bold',pad=6)
        ax.set_xlim(0,24);ax.set_ylim(-2,103);ax.set_xticks([0,6,12,18,24]);ax.set_yticks([0,25,50,75,100])
        ax.grid(axis='y',lw=.38,color='#c8cfd5')
        if j==0:ax.set_ylabel(v.capitalize()+' (%)')
        for a,col,style in [('P',navy,'-'),('B2',red,'--'),('B2M',green,':')]:
            rows=[r for r in t if r['arm']==a and r['family']==f]
            ax.plot([float(r['end_s']) for r in rows],[100*float(r[v]) for r in rows],label=a,color=col,ls=style,lw=1.45 if a!='B2' else 1.1)
fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',frameon=False,ncol=3,bbox_to_anchor=(.52,1.013))
fig.text(.53,.043,'Seconds after disruption',ha='center')
save(fig,'trajectory')
r=data('effects')
fig,axes=plt.subplots(1,2,figsize=(7.08,2.37))
fig.subplots_adjust(left=.155,right=.966,bottom=.19,top=.755,wspace=.18)
labels=['Site outage','Cascade','Backhaul','Surge','Backup','Compound']
for j,k in enumerate(['deficit','loss']):
    ax=axes[j]
    ax.set_title(['Critical deficit (s)','Ordinary loss (percentage points)'][j],weight='bold',fontsize=8)
    ax.set_yticks(range(6),labels if not j else ['']*6)
    ax.set_ylim(5.5,-.5)
    for h in [0,2,4]:ax.axhspan(h-.49,h+.49,color='#f0f3f6',lw=0)
    ax.axvline(0,c='#4b525c',lw=.8)
    ax.set_xlim(*[(-3.55,1.32),(-25,3)][j])
    ax.set_xticks([[-3,-2,-1,0,1],[-24,-18,-12,-6,0]][j])
    for a,col,sym,offset in [('B2',red,'o',-.14),('B2M',green,'s',.14)]:
        for h,row in enumerate(r for r in r if r['comparison']=='P-vs-'+a):
            x=float(row[k]);y=h+offset
            ax.plot([0,x],[y,y],color=col,lw=.85)
            ax.plot(x,y,marker=sym,color=col,ms=3.9)
fig.legend([Line2D([],[],color=c,marker=m,ms=4,lw=.9) for c,m in [(red,'o'),(green,'s')]],['P vs. B2','P vs. B2M'],loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(.55,1.02))
save(fig,'effects')
