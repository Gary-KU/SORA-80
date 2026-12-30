"""SORA 80 IPS. Millimetres. Run beside SORA80_FFC.step using CadQuery 2.8.
CERN-OHL-P-2.0. See native-fit.md for assumptions and limitations.
"""
from math import *
from pathlib import Path
import cadquery as cq, csv
out=Path(__file__).resolve().parent
Y0=-7.14
T=.12
ZEND=5.
# front view. x relative to screen centre, u from common dimension origin.
# end radii omitted, side lug retained, small shoulder chamfers approximated.
LCD=[(-5.62,0),(4.9,0),(4.15,1.32),(4.15,2.29),(-1.84,16.51),(-1.84,39.98),(-8.38,39.98),(-8.38,16.51),(-6.39,8.49),(-6.39,2.86),(-2.91,2.80),(-2.91,2.00),(-4.26,1.36)]
TP=[(-2.52,0),(2.48,0),(2.48,9.90),(4.27,20.9),(4.27,30.81),(5.08,31.38),(8.77,31.58),(9.28,32.1),(9.28,34.46),(8.77,34.94),(5.08,34.94),(4.27,35.75),(4.27,41.93),(-.41,41.93),(-.54,18.89),(-2.52,7.9)]
class Route:
 def __init__(self,name,poly,x,y,z,r,q,a):
  self.name=name;self.poly=poly;self.x=x;self.y=y;self.z=z;self.r=r;self.q=q;self.a=a
  self.L=L=max(u for _,u in poly)
  self.xt=xt=sum(x for x,u in poly if u==L)/2
  self.theta=th=atan2(xt-x,y-Y0+L)
  self.c=cos(th);self.k=sin(th)
  self.h=h=z-2*r-ZEND-2*q
  assert h>=0
  self.d=d=(hypot(x-xt,y-Y0+L)-pi*(r+q)-h)/2
  b=a+pi*r;f=b+d;g=f+pi*q/2;i=g+h;j=i+pi*q/2
  self.breaks=(a,b,f,g,i,j)
  self.st=st=[(self.k*x+self.c*u,self.c*x-self.k*u) for x,u in poly]
  tip=self.xyz(self.k*xt+self.c*L,self.c*xt-self.k*L)
  assert (tip-cq.Vector(x,y,ZEND)).Length<1.e-8
  self.straight=min(s for s,t in st if abs(s-L)<1)-j
  print(name,'theta,d,h,end straight,breaks',degrees(th),d,h,self.straight,self.breaks,flush=True)
 def path(self,s):
  a,b,f,g,i,j=self.breaks;r=self.r;q=self.q;z=self.z;zm=z-2*r;D=a-self.d
  if s<=a:return s,z,1,0
  if s<b:
   v=(s-a)/r;return a+r*sin(v),z-r+r*cos(v),cos(v),-sin(v)
  if s<=f:return a-(s-b),zm,-1,0
  if s<g:
   v=(s-f)/q;return D-q*sin(v),zm-q+q*cos(v),-cos(v),-sin(v)
  if s<=i:return D-q,zm-q-(s-g),0,-1
  if s<j:
   v=(s-i)/q;return D-q*cos(v),ZEND+q-q*sin(v),sin(v),-cos(v)
  return D+s-j,ZEND,1,0
 def xyz(self,s,t,w=0):
  F,Z,df,dz=self.path(s);F-=dz*w
  return cq.Vector(self.c*t+self.k*F,Y0+self.k*t-self.c*F,Z+w*df)
 def section(self,s):
  ts=[t+(v-t)*(s-a)/(b-a) for (a,t),(b,v) in zip(self.st,self.st[1:]+self.st[:1]) if min(a,b)-1e-9<=s<=max(a,b)+1e-9 and abs(b-a)>1e-10]
  return [self.xyz(s,t,w)for t,w in [(min(ts),-T/2),(max(ts),-T/2),(max(ts),T/2),(min(ts),T/2)]]
 def solid(self):
  cuts=sorted(set([s for s,t in self.st]+list(self.breaks)))
  cuts[0]+=.00002;cuts[-1]-=.00002
  faces=[]
  for l,u in zip(cuts,cuts[1:]):
   a,b,f,g,i,j=self.breaks
   curved=any(p<.5*(l+u)<q for p,q in [(a,b),(f,g),(i,j)])
   N=max(6,ceil((u-l)/.115)) if curved else 1
   rows=[self.section(l+(u-l)*n/N)for n in range(N+1)]
   edges=[cq.Edge.makeSpline(list(pts)) if curved else cq.Edge.makeLine(*pts) for pts in zip(*rows)]
   for m in range(4):faces.append(cq.Face.makeRuledSurface(edges[m],edges[(m+1)%4]))
  for s in (cuts[0],cuts[-1]):faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon(self.section(s),close=True)))
  sh=cq.Solid.makeSolid(cq.Shell.makeShell(faces))
  area=abs(sum(x*v-u*y for (x,u),(y,v) in zip(self.poly,self.poly[1:]+self.poly[:1])))*.5
  print('volume reconstructed / developed',sh.Volume(),area*T,sh.isValid(),flush=True)
  assert sh.isValid() and abs(sh.Volume()-area*T)<.005
  return sh
def routes():
 return [Route('Native_LCD_21P',LCD,-4.572,10.528,10.89,1.08,1.4,.22),Route('Native_TP_15P',TP,4.4964,10.33781,11.53,1.59,1.35,.25)]
def build(source):
 rr=routes()
 shapes={};colors={}
 for sh,n,loc,color in source:
  k=n.split('/')[-1];shapes[k]=sh.moved(loc);colors[k]=color
 for r,socket,width,col in zip(rr,['Tiky_U5','Tiky_U4'],[6.88,5.04],[(.99,.49,.06),(.03,.71,.86)]):
  shapes[r.name]=r.solid();colors[r.name]=cq.Color(*col)
  # Synthetic pocket only. Never change PCB or socket placement.
  port=cq.Workplane('XY').box(width,2.4,.40).translate((r.x,r.y+1.06,ZEND)).val()
  shapes[socket]=shapes[socket].cut(port)
 ass=cq.Assembly(name='SORA80')
 for k,sh in shapes.items():ass.add(sh,name=k,color=colors[k])
 return ass,shapes,rr
def check(shapes,rr):
 rows=[]
 for r in rr:
  body=shapes[r.name];bb=body.BoundingBox()
  for k,obj in shapes.items():
   if k==r.name:continue
   b=obj.BoundingBox()
   low=max(bb.xmin-b.xmax,b.xmin-bb.xmax,bb.ymin-b.ymax,b.ymin-bb.ymax,bb.zmin-b.zmax,b.zmin-bb.zmax)
   if low>2 and k not in ('FFC40','PCB','Speaker'):continue
   if r==rr[1] and k==rr[0].name:continue
   d=body.distance(obj)
   vol=0
   if d<1e-5:
    hit=body.intersect(obj);vol=hit.Volume()
    if vol>0: print(hit.Center().toTuple(),flush=True)
   print(r.name,k,round(d,5),round(vol,6),flush=True)
   rows.append((r.name,k,round(d,5),round(vol,6)))
 with (out/'native-check.csv').open('w',newline='')as f:
  w=csv.writer(f);w.writerow(['flex','body','gap_mm','intersection_mm3']);w.writerows(rows)
if __name__=='__main__':
 a,parts,rs=build(cq.Assembly.importStep(str(out/'SORA80_FFC.step')))
 a.export(str(out/'SORA80_IPS_Tails.step'))
 check(parts,rs)
