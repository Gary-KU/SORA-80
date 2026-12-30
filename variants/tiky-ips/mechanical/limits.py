"""Slot sensitivity and straight insertion gauges. See native-fit.md. MIT."""
from native_tails import *
from contextlib import redirect_stdout
import io
def variant(r,dl,extra):
 # keep distal tab, shoulders and terminal unchanged. Vary long straight.
 poly=[(x,u+dl if u>=30 else u)for x,u in r.poly]
 with redirect_stdout(io.StringIO()):
  return Route(r.name,poly,r.x,r.y-extra,r.z,r.r,r.q,r.a)
def clearance(r):
 # signed point distance to extrusion of 22 x 3.5 R1 slot wall including plate faces
 _,_,a,_,_,b=r.breaks
 def gap(pt):
  x,y,z=pt.toTuple()
  dx=abs(x-2.081)-10;dy=abs(y-19.426)-.75
  wall=1-hypot(max(0,dx),max(0,dy))-min(0,max(dx,dy))
  dz=max(6-z,z-7.6)
  return hypot(max(0,wall),max(0,dz))+min(0,max(wall,dz))
 return min(gap(p) for s in sorted({a+(b-a)*i/600 for i in range(601)}|{s for s,t in r.st if a<s<b})for p in r.section(s))
def main():
 rs=routes()
 with (out/'sensitivity.csv').open('w',newline='')as f:
  w=csv.writer(f);w.writerow(['flex','delta_length_mm','extra_insertion_mm','slot_gap_sampled_mm','straight_outside_socket_mm'])
  for r in rs:
   for extra in [0,.2,.4]:
    for n in range(-16,7):
     v=variant(r,n/10,extra)
     w.writerow([r.name,n/10,extra,round(clearance(v),4),round(v.straight-1.9-extra,4)])
 shapes={n.split('/')[-1]:sh.moved(loc)for sh,n,loc,col in cq.Assembly.importStep(str(out/'SORA80_IPS_Tails.step'))}
 with (out/'gauges.csv').open('w',newline='')as f:
  w=csv.writer(f);w.writerow(['gauge','obstacle','gap_mm','intersection_mm3'])
  def test(label,g,ob,o):
   gap=g.distance(o);vol=g.intersect(o).Volume() if gap<1e-5 else 0
   w.writerow([label,ob,round(gap,5),round(vol,6)])
  first=None
  for r in reversed(rs):
   tp=r==rs[1];port='Tiky_U4' if tp else 'Tiky_U5'
   # align nominal contact axis, straight feed of the tab through adapter alone
   x0,x1=((-0.54,9.28) if tp else (-8.38,-1.84))
   feed=cq.Workplane('XY').box(x1-x0,.25,8).translate((r.x-r.xt+(x0+x1)/2,19.426,6.8)).val()
   test(r.name+'_feed',feed,'Adapter',shapes['Adapter'])
   if first is not None:test('LCD_feed',feed,'TP_feed',first)
   first=feed
   # 3 mm tip swept along -Y into synthetic mouth
   sweep=cq.Workplane('XY').box(4.71 if tp else 6.54,4.9,.20).translate((r.x,r.y+2.45,ZEND)).val()
   for k in (port,'Adapter','ESP'):test(r.name+'_plug',sweep,k,shapes[k])
   for dl,ex in [(-.5,0),(-.5,.2),(0,.4),(-1,0)]:
    if tp:
     v=variant(r,dl,ex)
     test('TP_dL%+.1f_deeper%.1f'%(dl,ex),v.solid(),'Adapter',shapes['Adapter'])
if __name__=='__main__':main()
