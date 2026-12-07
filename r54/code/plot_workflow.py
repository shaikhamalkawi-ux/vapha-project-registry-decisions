#!/usr/bin/env python3
"""Scientific figure; matplotlib needed only for regeneration."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'expected/rolling_audit.csv').open() as f:r=list(csv.DictReader(f))
with (ROOT/'expected/fixed_cohort_audit.csv').open() as f:cards=list(csv.DictReader(f))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42,'ps.fonttype':42})
fig,axes=plt.subplots(1,2,figsize=(6.5,3.45),sharey=True,gridspec_kw={'width_ratios':[1.06,1]})
blue='#246784';amber='#b56b25';green='#3a866d';gray='#717b85'
for i,row in enumerate(r):
    lo,hi=float(row['lower_pct']),float(row['upper_pct'])
    axes[0].plot([lo,hi],[i,i],color=blue,lw=2.5,solid_capstyle='round')
    axes[0].scatter([lo,hi],[i,i],color=blue,s=13,zorder=3)
    axes[0].scatter(float(row['official_pct']),i+0.14,marker='D',s=21,color=amber,zorder=4)
    axes[0].text(1,i-0.20,f"{int(row['positive'])} positive / {int(row['unresolved'])} unresolved",fontsize=7,color=gray)
    for mode,offset,color,ls in [('current_report',-.08,blue,'-'),('last_observed_archive',.12,green,'--')]:
        c=next(c for c in cards if c['baseline_quarter']=='FY2024_Q4' and c['readout_quarter']==row['quarter'] and c['evidence_mode']==mode)
        a,b=float(c['lower_pct']),float(c['upper_pct'])
        axes[1].plot([a,b],[i+offset,i+offset],color=color,lw=2.2,ls=ls)
        axes[1].scatter([a,b],[i+offset,i+offset],color=color,s=15,zorder=3)
for ax in axes:
    ax.axvline(90,color='#a73f42',ls=':',lw=1.5)
    ax.set_xlim(-1,103);ax.set_xticks([0,25,50,75,90,100]);ax.tick_params(axis='x',labelsize=7)
    ax.set_xlabel('Project-success fraction (%)')
    ax.grid(axis='x',alpha=.14)
    ax.spines[['top','right','left']].set_visible(False)
    ax.tick_params(axis='y',length=0)
    ax.set_ylim(4.55,-.6)
axes[0].set_yticks(range(5),[x['quarter'].replace('_',' ') for x in r])
axes[0].set_title('(a) Each report roster',loc='left',fontweight='bold',fontsize=8.5)
axes[1].set_title('(b) Original 17-project roster',loc='left',fontweight='bold',fontsize=8.5)
axes[0].plot([],[],color=blue,lw=2.5,label='Unqualified-statement bounds')
axes[0].scatter([],[],color=amber,marker='D',label='Official, including forecasts')
axes[1].plot([],[],color=blue,lw=3,label='Current report only')
axes[1].plot([],[],color=green,lw=3,ls='--',label='Last observed archive')
for ax in axes:ax.legend(loc='upper left',bbox_to_anchor=(-.02,-.22),frameon=False,fontsize=7)
fig.subplots_adjust(left=.145,right=.98,top=.88,bottom=.30,wspace=.15)
dest=ROOT/'docs';dest.mkdir(exist_ok=True)
fig.savefig(dest/'figure4_doe.pdf',bbox_inches='tight')
fig.savefig(dest/'figure4_doe.png',dpi=180,bbox_inches='tight')
plt.close(fig)
