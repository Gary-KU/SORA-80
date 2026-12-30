"""Partial sensitivity checks in mm. MIT. No supplier Rmin implied."""
from limits import *
rs=routes()
with (out/'bend-window.csv').open('w',newline='')as f:
 w=csv.writer(f);w.writerow(['flex','root_inner_R','slot_inner_R','min_unbent_root','z_between_turns','gap_to_panel_back_plane','gap_to_adapter_top_plane','slot_sampled_gap'])
 for r in rs:
  first=(r.a-max(x*r.k for x,u in r.poly if u==0))/r.c
  for pre in (first,.5,1):
   for inc in (0,.10,.25,.50):
    R=r.r+inc;mid=r.z-2*R;h=mid-ZEND-2*r.q
    slot='infeasible'
    if h>=0:
     with redirect_stdout(io.StringIO()):v=Route(r.name,r.poly,r.x,r.y,r.z,R,r.q,r.a+(pre-first)*r.c)
     slot=round(clearance(v),4)
    w.writerow([r.name,round(R-T/2,3),round(r.q-T/2,3),round(pre,4),round(h,4),round(10-mid-T/2,4),round(mid-T/2-7.6,4),slot])
