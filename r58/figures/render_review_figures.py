"""Publication graphics from frozen figure inputs and already reported aggregates.
Does not open raw registry sources or reclassify any project. Figures 2 and 3
retain their prior verified vectors. Run from the source directory.
"""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import csv,json,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.text import Text
R=Path(__file__).resolve().parent; OUT=R/'figures'
I=json.loads((R/'figure_review_inputs.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.4,'axes.labelsize':9.6,'xtick.labelsize':9,'ytick.labelsize':9,'pdf.fonttype':42,'axes.linewidth':1,'axes.edgecolor':'#242424','text.color':'#182b36','axes.labelcolor':'#182b36','xtick.color':'#242424','ytick.color':'#242424','savefig.facecolor':'white'})
INK='#182f3c'; TEAL='#006b67'; GRAY='#4c4c4c'; ORANGE='#8c4b15'
def pct(x):return float(F(x)*100)
def axis(ax,grid='x'):
 for k in ['top','right']:ax.spines[k].set_visible(False)
 ax.tick_params(length=3.3,width=1.15,pad=4,colors='#202020');ax.set_axisbelow(True);ax.grid(axis=grid,color='#d9dee1',lw=.55)
 for side in ('left','bottom'):ax.spines[side].set_color('#202020');ax.spines[side].set_linewidth(1.15)
 for label in ax.get_xticklabels()+ax.get_yticklabels():label.set_fontweight('medium')
 for label in (ax.xaxis.label,ax.yaxis.label):label.set_color('#202020');label.set_fontweight('medium')
def export(fig,name):
 fig.canvas.draw();ren=fig.canvas.get_renderer();b=fig.bbox
 outside=[]
 for t in fig.findobj(Text):
  if t.get_visible() and t.get_text():
   r=t.get_window_extent(ren)
   if r.x0<-1 or r.y0<-1 or r.x1>b.width+1 or r.y1>b.height+1:outside.append(t.get_text())
 assert not outside,(name,outside)
 fig.savefig(OUT/(name+'.pdf'),metadata={'Title':name.replace('_',' '),'Creator':'Publication figure renderer','CreationDate':None,'ModDate':None});plt.close(fig)
qa={}
# Figure 1: keep 26 exact x/y locations, no jitter, same scale and ticks.
f=R/'figure1_data.csv';assert hashlib.sha256(f.read_bytes()).hexdigest()=='7353f45ba85d8d9816ec435c3d2984c34771c3871ad50e077b8c8c87777c77a1'
rs=list(csv.DictReader(f.open()));assert len(rs)==26 and Counter(r['direction'] for r in rs)=={'Widened':18,'Narrowed':5,'Unchanged':3}
fig=plt.figure(figsize=(6.35,2.98));a=fig.add_axes([.10,.32,.39,.54]);a.set_aspect('equal');axis(a,'both');a.set(xlim=(-.12,6.05),ylim=(-.12,6.05),xticks=range(7),yticks=range(7),xlabel='Width at deadline (pp)',ylabel='Width at lag 3 (pp)')
a.plot([0,6],[0,6],color=GRAY,lw=1.1,ls='--',zorder=1)
series=[]
for h,m,c in [('3','o',INK),('6','s',TEAL),('12','^',GRAY)]:
 g=[r for r in rs if r['horizon']==h];xy=[[pct(r['width0_exact']),pct(r['width3_exact'])] for r in g];sc=a.scatter(*zip(*xy),marker=m,s=30,facecolors='none',edgecolors=c,linewidths=1.25,zorder=3,label=h+' months');assert sc.get_offsets().tolist()==xy;series.extend(xy)
fig.text(.035,.955,'(a) Current-report MW widths',fontsize=10.6,fontweight='bold',va='top');fig.text(.035,.102,'18 widened  •  5 narrowed  •  3 equal',fontsize=9.2,fontweight='medium')
handles=[Line2D([0],[0],marker=m,color=c,markerfacecolor='none',ls='',label=h+' mo.',ms=5.2,mew=1.2) for h,m,c in [('3','o',INK),('6','s',TEAL),('12','^',GRAY)]]+[Line2D([0],[0],ls='--',lw=1,color=GRAY,label='Equal')]
fig.legend(handles=handles,loc='lower left',bbox_to_anchor=(.035,.018),ncol=4,fontsize=8.1,frameon=False,handletextpad=.3,columnspacing=.7,borderaxespad=0)
# Right panel: already reported widening counts, separate metric rows.
b=fig.add_axes([.62,.37,.34,.43]);axis(b);b.set(xlim=(0,26),ylim=(1.55,-.55),yticks=[0,1],yticklabels=['Count','MW'],xticks=[0,5,10,15,20,26],xlabel='Cohorts with wider hull (of 26)');b.xaxis.label.set_size(8.7)
for i,(k,(current,retained)) in enumerate(I['retention'].items()):
 b.plot([retained,current],[i,i],lw=1.5,color='#929ca2',zorder=2);b.scatter(current,i,marker='o',s=44,facecolors='white',edgecolors=INK,linewidths=1.5,zorder=3);b.scatter(retained,i,marker='s',s=36,facecolors=TEAL,edgecolors=TEAL,zorder=4)
 for x in [retained,current]: b.annotate(str(x),(x,i),xytext=(0,7),textcoords='offset points',ha='center',va='bottom',fontsize=9.3,color=INK,fontweight='medium')
fig.text(.56,.955,'(b) Retention-rule sensitivity',fontsize=10.6,fontweight='bold',va='top');fig.legend(handles=[Line2D([0],[0],marker='o',mfc='white',mec=INK,ms=6,mew=1.4,ls='',label='Current report'),Line2D([0],[0],marker='s',mfc=TEAL,mec=TEAL,ms=5.5,ls='',label='Absence only')],loc='lower left',bbox_to_anchor=(.55,.075),frameon=False,ncol=1,fontsize=8.6,handletextpad=.5,labelspacing=.35)
export(fig,'figure1_width');qa['figure1']={'points':len(series),'retention_counts':I['retention'],'current_directions':dict(Counter(r['direction'] for r in rs))}
# Figure 4: panel-specific targets and measures; no pooling; explicit decisions.
fig=plt.figure(figsize=(6.35,4.36));fig.text(.02,.97,'(a) DOE: reported fractions and nonforecast evidence',fontsize=10.4,fontweight='bold',va='top');fig.text(.02,.485,'(b) Hydrogen: sensitivity to planned-date statements',fontsize=10.4,fontweight='bold',va='top')
for key,pos,heading_y,threshold,thlabel in [('doe',[.35,.585,.48,.29],.90,90,'Official target: 90%'),('hydrogen',[.35,.10,.48,.29],.415,50,'Illustrative: 50%')]:
 rs=I[key];ax=fig.add_axes(pos);ax.set(xlim=(-1,101),ylim=(len(rs)-.47,-.53),xticks=[0,20,40,60,80,100],yticks=range(len(rs)),yticklabels=[r['label'].replace('Baseline MW','MW').replace('Operation dates only','Dates only') for r in rs]);axis(ax);ax.tick_params(axis='y',labelsize=8.9,pad=5);ax.axvline(threshold,lw=1.2,ls='--',color=GRAY,zorder=1);ax.text(threshold,1.075,thlabel,ha='center' if key=='hydrogen' else 'right',va='bottom',transform=ax.get_xaxis_transform(),fontsize=8.6,color=GRAY)
 ax.set_xlabel('Documentary fraction (%)',fontsize=9.2,labelpad=3)
 if key=='doe':ax.set_xlabel('Project success fraction (%)',fontsize=9.2,labelpad=3)
 stateax=fig.add_axes([.855,pos[1],.14,pos[3]]);stateax.set(xlim=(0,1),ylim=(len(rs)-.47,-.53));stateax.axis('off');stateax.text(.98,1.075,'Decision',transform=stateax.transAxes,ha='right',va='bottom',fontsize=8.8,fontweight='bold')
 for i,r in enumerate(rs):
  l,u=pct(r['lower']),pct(r['upper']);y=i-.14 if key=='doe' else i;color=INK if key=='doe' or r.get('rule')=='statement' else TEAL;line=ax.hlines(y,l,u,color=color,lw=2.4,linestyle='-' if key=='doe' or r.get('rule')=='statement' else (0,(3,1.5)),zorder=3);assert line.get_segments()[0].tolist()==[[l,y],[u,y]];ax.vlines([l,u],y-.10,y+.10,lw=1.2,color=color,zorder=3)
  if 'official' in r:ax.scatter(pct(r['official']),i+.18,marker='D',s=26,facecolor='white',edgecolor=INK,linewidth=1.2,zorder=5,clip_on=False)
  stateax.text(.98,i,r['state'],ha='right',va='center',fontsize=8.7,color=ORANGE if r['state']=='Unresolved' else INK,fontweight='bold' if r['state']=='Unresolved' else 'normal')
 if key=='doe':
  fig.legend(handles=[Line2D([0],[0],marker='D',mfc='white',mec=INK,ms=5,ls='',label='Published fraction'),Line2D([0],[0],color=INK,lw=2.4,label='Nonforecast hull')],loc='upper left',bbox_to_anchor=(.02,.916),ncol=2,fontsize=8.6,frameon=False,borderaxespad=0,handletextpad=.5,columnspacing=1.3)
export(fig,'figure4_admission');qa['figure4']={'DOE_intervals':len(I['doe']),'official_markers':len(I['doe']),'hydrogen_intervals':len(I['hydrogen']),'inputs':'figure_review_inputs.json'}
# Supplement S1: exact same endpoints and displayed rounding, with clearance from x-axis.
rs=list(csv.DictReader((R/'figureS1_data.csv').open()));fig=plt.figure(figsize=(6.105,2.14));ax=fig.add_axes([.24,.27,.68,.60]);ax.set(xlim=(0,100),ylim=(2.48,-.48),xticks=[0,20,40,60,80,100],yticks=range(3),yticklabels=[r['horizon']+' months ('+r['cohorts']+')' for r in rs],xlabel='Baseline nameplate MW documented in horizon (%)');axis(ax);ax.tick_params(axis='y',pad=5)
for i,r in enumerate(rs):
 l,u=pct(r['lower_exact']),pct(r['upper_exact']);seg=ax.hlines(i,l,u,lw=3.4,color=INK,zorder=3);assert seg.get_segments()[0].tolist()==[[l,i],[u,i]];ax.vlines([l,u],i-.10,i+.10,lw=1.25,color=INK,zorder=3);ax.annotate(f'{l:.2f}',(l,i),xytext=(-4,0),textcoords='offset points',ha='right',va='center',fontsize=9);ax.annotate(f'{u:.2f}',(u,i),xytext=(4,0),textcoords='offset points',ha='left',va='center',fontsize=9)
export(fig,'fig1_envelopes');qa['S1']={'envelopes':3,'source':'figureS1_data.csv'}
(R/'figure_review_render_QA.json').write_text(json.dumps(qa,indent=2)+'\n')
print(json.dumps(qa))
