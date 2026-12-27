import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D

fig, ax = plt.subplots(figsize=(18, 8.6), dpi=180)
fig.patch.set_facecolor("#F6F8FC")
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
fig.subplots_adjust(0,0,1,1)
dark="#172A42"; gray="#4C6076"; edge="#6C8295"
ax.text(.035,.954,"Student Research Assessment Agent",fontsize=26,weight="bold",color=dark,va="top")
ax.text(.035,.901,"LOCAL-FIRST  /  EVIDENCE-BASED ACADEMIC REVIEW",fontsize=12.5,weight="bold",color="#49758B",va="top")
ax.text(.965,.95,"PROPOSED ARCHITECTURE   v0.1",fontsize=10.5,weight="bold",color="#6B7C90",ha="right",va="top")

cols=[(.025,.166,"01","INPUTS"),(.215,.166,"02","INTAKE"),(.405,.19,"03","REVIEW ENGINES"),(.62,.165,"04","EVIDENCE & APPROVAL"),(.81,.165,"05","OUTPUTS")]
for x,w,n,t in cols:
    ax.add_patch(FancyBboxPatch((x,.145),w,.692,boxstyle="round,pad=0.008,rounding_size=0.014",fc="#FFFFFF",ec="#E2E9F0",lw=1.1,zorder=0))
    ax.text(x+.012,.812,n,fontsize=12,weight="bold",color="#53829A",va="top")
    ax.text(x+.012,.781,t,fontsize=11.3,weight="bold",color=dark,va="top")

def card(x,y,w,h,title,body,fill,stroke,ls="-",ts=11.8,bs=10.4):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.005,rounding_size=0.012",fc=fill,ec=stroke,lw=1.5,linestyle=ls,zorder=4))
    ax.text(x+.012,y+h-.025,title,fontsize=ts,weight="bold",color=dark,va="top",zorder=5)
    ax.text(x+.012,y+h-.070,body,fontsize=bs,color=gray,va="top",linespacing=1.45,zorder=5)
    return (x,y,w,h)

def left(c): x,y,w,h=c; return x,y+h/2
def right(c): x,y,w,h=c; return x+w,y+h/2
def top(c): x,y,w,h=c; return x+w/2,y+h
def bottom(c): x,y,w,h=c; return x+w/2,y
def segment(a,b,arrow=False,dashed=False):
    if arrow:
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=14,linewidth=1.5,color=edge,linestyle="--" if dashed else "-",zorder=2,shrinkA=0,shrinkB=1))
    else:
        ax.add_line(Line2D([a[0],b[0]],[a[1],b[1]],lw=1.5,color=edge,linestyle="--" if dashed else "-",zorder=2))
def route(points,dashed=False):
    for i in range(len(points)-1): segment(points[i],points[i+1],i==len(points)-2,dashed)
def elbow(a,b,m,dashed=False):
    route([a,(m,a[1]),(m,b[1]),b],dashed)

c1=card(.037,.545,.142,.185,"Instructor","Approved topic\nRubric & template\nDeliverable checklist","#E9F0FF","#8CA8DF")
c2=card(.037,.30,.142,.185,"Student submission","Paper & slides\nCode, data, results\nReferences","#E9F0FF","#8CA8DF",ts=11.2)
c3=card(.227,.545,.142,.185,"Safe intake","Inventory files\nCheck types, versions\nTreat inputs as untrusted","#F1F5F9","#A7B8CA",bs=10)
c4=card(.227,.30,.142,.185,"Read-only extraction","Text, tables, metadata\nSaved results & rules\nSource locations","#F1F5F9","#A7B8CA",ts=10.9,bs=10)
c5=card(.417,.56,.166,.17,"Rule-based validators","Template & file checks\nClaims vs. saved evidence\nDataset / run consistency","#E3F5EF","#4EA795",ts=11.6,bs=10.1)
c6=card(.417,.365,.166,.16,"AI reviewer (optional)","Scope, method & reasoning\nRubric-guided feedback\nLocal or authorized model","#EEEBFA","#9C90CD",ts=11.3,bs=10)
c7=card(.417,.174,.166,.155,"Reproduce (optional)","Approved isolated run\nRestricted access\nNo host secrets","#FFF3DA","#C79A4C","--",ts=11.5,bs=10)
c8=card(.632,.507,.141,.223,"Evidence register","Confirmed\nInconsistent\nMissing\nHuman review\nEach finding has a source","#EDF4F7","#9BBDC8",ts=11.1,bs=10)
c9=card(.632,.253,.141,.183,"Instructor approval","Review evidence\nApprove proposed scores\nDecide final grade","#FFF0D4","#D59C43",ts=11.2,bs=10)
c10=card(.822,.545,.141,.185,"Review report","Evidence & findings\nMissing materials\nRevision recommendations","#E8F5EB","#79AC8B",ts=11.4,bs=10)
c11=card(.822,.30,.141,.185,"Approved export","CSV / spreadsheet\nApproved feedback\nNo automatic LMS writes","#E8F5EB","#79AC8B",ts=11.3,bs=10)

# Inputs converge at intake; then intake to extraction.
segment(right(c1),left(c3),True)
elbow(right(c2),left(c3),.201)
segment(bottom(c3),top(c4),True)
# Extraction splits into all three review engines. Dashed optional execution.
for c in [c5,c6,c7]: elbow(right(c4),left(c),.392,c==c7)
# Review evidence converges, optional reproduction shown with dashed route.
for c in [c5,c6,c7]: elbow(right(c),left(c8),.607,c==c7)
segment(bottom(c8),top(c9),True)
# Instructor approval leads to both outputs.
for c in [c10,c11]: elbow(right(c9),left(c),.797)
# Footer, consistent privacy and human decision boundary.
ax.add_line(Line2D([.035,.965],[.112,.112],lw=1,color="#D8E2EB"))
ax.text(.035,.073,"PRIVACY BY DESIGN",fontsize=11,weight="bold",color="#49758B",va="center")
ax.text(.165,.073,"Real student files stay local. Public repository contains synthetic fixtures only.",fontsize=11,color=gray,va="center")
ax.text(.965,.073,"No autonomous grading  •  No unapproved code execution",fontsize=10.5,color=gray,ha="right",va="center")
fig.savefig("architecture.png",facecolor=fig.get_facecolor())
fig.savefig("architecture.svg",facecolor=fig.get_facecolor())
