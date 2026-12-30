"""SORA 80 | Handheld audio prototype. Units mm. Rebuild with CadQuery 2.8 + trimesh.
PCB top is z=0. Viewed from front, USB at six o'clock. Run from desired output directory."""
import cadquery as cq, math, os, sys, json, pathlib, itertools, trimesh
from math import cos,sin,pi,radians
from pathlib import Path
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
OUT.mkdir(parents=True,exist_ok=True)
R=43.8
D=40.55 # radius to uncompressed edge pads
TOP=12.0
BOT=-16.4
AX,AY=20.9068,-.45
XF,YF=0,14.6
XS,YS=-6.4,-23.65
XM,YM=29.0018,12.8135
ACT=19.08
def disk(r,z1,z2,x=0,y=0):return cq.Workplane('XY').circle(r).extrude(z2-z1).translate((x,y,z1))
def ring(r,ri,z1,z2,x=0,y=0):return cq.Workplane('XY').circle(r).circle(ri).extrude(z2-z1).translate((x,y,z1))
def box(x,y,w,d,z1,z2,r=0):
 a=cq.Workplane('XY').box(w,d,z2-z1)
 if r:a=a.edges('|Z').fillet(r)
 return a.translate((x,y,(z1+z2)*.5))
def rot(a,deg):return a.rotate((0,0,0),(0,0,1),deg)
def slot(x,y,z,l,w,h,r,angle=0):
 return rot(cq.Workplane('XY').box(l,w,h).edges('|X').fillet(r),angle).translate((x,y,z))
def show(s):print(s,flush=True)
upper=disk(R,-.80,TOP).edges('>Z').fillet(5.3).edges('<Z').fillet(.45)
lower=disk(R,BOT,-1.05).edges('<Z').fillet(5.4).edges('>Z').fillet(.45)
upper=upper.cut(disk(D,-3,9.90).edges('>Z').fillet(2.25)).union(ring(41.52,D,-1.75,-.74))
lower=lower.cut(disk(D,-15.0,1).edges('<Z').fillet(2.3)).cut(disk(41.82,-2.37,1))
# PCB bearing pads with the closing tape defining plane separation
for deg in (30,132,230,334):
 upper=upper.union(rot(box(39.5,0,4.4,5,0,2.15,.6),deg))
 lower=lower.union(rot(box(39.65,0,4.7,5,-4.15,-1.90,.6),deg))
# Plug sockets and wire pass-through. Cut both halves to prevent parting-line lips.
usb=slot(.3818,-42,1.7,11.5,14,8.4,2.15,90)
sd=slot(42,-.02,.9,11,14.6,4.10,1.45)
u,v=cos(radians(59)),sin(radians(59))
jack=slot(-14.084-2*u,-36.69-2*v,-4.45,13,11.3,10.4,4.64,59)
cable=rot(box(40.09,0,4.20,6.0,-4.2,5.0,.65),208)
upper=upper.cut(box(41.8,0,8.,14.6,-2.2,.7))
for cut in (usb,sd,jack,cable,box(.38,-40,10.55,2.9,-2.,.45)):upper=upper.cut(cut);lower=lower.cut(cut)
# Connector J6 exits toward the left. Increase free depth without opening the shell.
upper=upper.cut(rot(box(40.15,0,4.0,5.8,-2.4,7.15,.48),189.6))
# Outer offset power plunger with internal retaining flange
upper=upper.cut(slot(-42,0,.86,8,5.30,2.70,1.24))
key=slot(-42.90,0,.86,3.9,4.8,2.20,1.03).edges('<X').fillet(.38)
key=key.union(slot(-41.19,0,.86,.78,6.27,2.74,1.21)).union(slot(-40.51,0,.86,.85,1.6,1.14,.48))
# inner captive key guide
upper=upper.cut(slot(-40.05,0,.86,3.4,6.95,3.27,1.44))
# TK015F5785. Front-mounted lens, rear-access custom adapter.
# 1.8 mm cover assumption from the manufacturer's side view. Check actual bevel and usable land.
rim=disk(25.45,11.3,13.80,XF,YF).edges('>Z').fillet(1.45)
upper=upper.union(rim)
upper=upper.cut(disk(20.72,7.0,15,XF,YF)).cut(disk(22.55,11.5,15,XF,YF))
upper=upper.cut(cq.Workplane('XY').newObject([cq.Solid.makeCone(22.55,23.05,.55,cq.Vector(XF,YF,13.37))]))
tunnel=box(0,YF-21.5,19.0,5.6,7.0,11.82,.78)
upper=upper.cut(tunnel)
# Six interrupted ledges, 0.2mm PSA. Keep tails and NPTH holes clear.
adh={}
def land(z1,z2,deg):
 piece=ring(22.25,20.87,z1,z2).intersect(box(21.5,0,3.2,8,z1-.5,z2+.5,.45))
 return rot(piece,deg).translate((XF,YF,0))
for i,a in enumerate((24,65,115,156,212,328)):
 upper=upper.union(land(7.8,10.55,a))
 adh['Adapter_bond_'+str(i+1)]=land(7.60,7.8,a)
# Shallow thumb registration dish, offset from speaker
# Cubic blend at both the centre of the thumb pad and its edge
dish=(cq.Workplane('XZ').moveTo(0,TOP-.62).bezier([(4,TOP-.62),(5.95,TOP),(8.6,TOP+.032)],includeCurrent=True)
 .lineTo(8.6,TOP+1).lineTo(0,TOP+1).close().revolve(360,(0,0),(0,1)))
upper=upper.cut(dish.translate((15,-20.8,0)))
# Recessed front gasket and grille. Sound port remains clear within gasket window.
socket=box(XS,YS,27,18,10,12.4,1.8).cut(box(XS,YS,24.7,15.7,9,13,.94)).cut(box(XS-13,YS,4,6,9,13))
upper=upper.union(socket.translate((0,0,-2.3)))
lengths=[5.2,7.75,9.35,10.35,10.95,11.15,10.95,10.35,9.35,7.75,5.2]
for i,L in enumerate(lengths):
 x=XS+(i-5)*1.87
 upper=upper.cut(cq.Workplane('XY').center(x,YS).slot2D(L,1.22,90).extrude(5).translate((0,0,9.0)))
show('front ok')
# Straight mic chimney. Bore diameter 1.6. Flexible gasket on underside of PCB.
lower=lower.union(disk(2.22,-15.25,-2.45,XM,YM))
lower=lower.union(cq.Workplane('XY').newObject([cq.Solid.makeCone(3.7,2.22,2.15,cq.Vector(XM,YM,-15.25))]))
lower=lower.cut(disk(.80,-17,-1,XM,YM))
lower=lower.cut(cq.Workplane('XY').newObject([cq.Solid.makeCone(1.35,.8,.55,cq.Vector(XM,YM,BOT-.01))]))
# Rear silicone foot locate
lower=lower.cut(ring(26.45,23.55,BOT-.4,BOT+.36))
# Battery bridge clears a 27.5 by 37.5 mm receiver with shield
for i,j in itertools.product([-1,1],repeat=2):
 lower=lower.union(box(17.4*i,2+18.4*j,4,5,-15.25,-13.38,.75))
tray=box(0,2,39.6,45,-13.2,-12.55,2)
# Slender edge lips embrace a rigid carrier sheet, not the pouch
for x in (-14.05,14.05):
 tray=tray.union(box(x,2,1.3,29,-12.7,-11.3,.3))
for sign in (-1,1):
 lower=lower.union(box(14.75*sign,2,1,21,-15.2,-13.95,.3))
 lower=lower.union(box(0,2+19.75*sign,18 if sign>0 else 5,1,-15.2,-13.95,.3).translate((0 if sign>0 else -8,0,0)))
show('rear ok')
# Assembly references, for layout and fit study only
speaker=box(XS,YS,24,15,3.30,8.90,1.05)
foam=box(XS,YS,23.85,14.85,8.90,9.90,1.1).cut(box(XS,YS,21,11.8,8.1,10.1,.9))
panel=disk(20.23,10.00,11.70,XF,YF)
lens=disk(22.16,11.70,13.50,XF,YF).edges('>Z').chamfer(.64)
active=disk(ACT,13.50,13.514,XF,YF)
adh['Panel_bond']=ring(21.98,20.90,11.5,11.7,XF,YF).cut(box(0,YF-21.5,20,6,11,12))
# PCB top looks toward main board; flip about Y. Three NPTH and a routed slot from Gerber.
wing=[(29.8,6.8),(28,8.6),(10,8.6),(10,-5.2),(28,-5.2),(29.8,-3.4)]
ear=cq.Workplane('XY',origin=(0,0,6)).polyline(wing).close().extrude(1.6)
fpcb=disk(22.5,6,7.6,XF,YF).union(ear).cut(box(2.081,YF+4.826,22,3.5,5.9,8,1.0))
for x,y in ((.204,19.458),(-19.735,-.1),(19.635,-.1)):
 fpcb=fpcb.cut(disk(1,5.85,8,-x,YF+y))
foamMic=ring(2.12,.85,-2.45,-1.6,XM,YM)
board=disk(40,-1.6,0).cut(disk(.25,-2,1,XM,YM))
coil=box(0,2,27.5,37.5,-14.90,-13.55,.65)
cell=box(0,2,25,40,-12.35,-3.85,1.9)
foot=ring(26.25,23.75,BOT-.7,BOT+.36).edges('<Z').fillet(.25)
# Simplified envelopes based on the populated board graphics
ports={'USB':box(.3818,-36.63,9,7.95,0,3.25,.38),
       'SD':box(31.33,-.02,15.8,12.25,0,1.95,.35),
       'PWR':box(-37.94,0,2.5,3,0,1.75).union(box(-39.54,0,.70,1.55,.35,1.36)),
       'Jack':rot(box(5.5,-.2,11,9,-7.65,-1.6).union(slot(-1.48,-.2,-4.58,3.1,6,5.8,2.87)),59).translate((-14.0839,-36.69,0)),

       'Cap':box(3.4068,-12.0415,6.6,6.6,0,.7,.2).union(disk(3.21,.65,7.7,3.4068,-12.0415)),
       # U1 is located by the pad array, not by the centre of the module body.
       # JLC 3D Model Transform: width 708.73866 mil, length 1003.97437 mil, local Y offset +143.7 mil.
       'ESP':box(-.00020,21.49950+143.7*.0254,708.73866*.0254,1003.97437*.0254,0,3.4,.24),
       'J2':box(-26.15,-17.3,8,7.6,0,6.3,.3),
       'J6':box(-31.9,-5.54,4.5,7.5,0,3.7,.3)}
# FPC3 and J1 use identical mount origins. Board top faces z+ / z- respectively.
FY=-21.9415
GAP=6.0
MOUTH=4.4
ENTRY=.75
DEPTH=3.00
LEN=40.
TONGUE=5.
LIP=.30
WEB=.15
WIDTH=10.5
y0,y1=FY-MOUTH,AY-MOUTH
z0,z1=ENTRY,GAP-ENTRY
zm=GAP*.5
rad=GAP*.5-ENTRY
yc=y0-(LEN-(AY-FY)-pi*rad)*.5+DEPTH
def conn(y,z,face):
 yc1=y+3.2
 solid=box(AX,yc1,14.1,6.4,z if face>0 else z-2,z+2 if face>0 else z,.1)
 # Seated tongue recess, allowance only. No contact spring or hinge details.
 return solid.cut(box(AX,y+DEPTH/2,10.75,DEPTH+.06,z+face*ENTRY-.21,z+face*ENTRY+.21))
ports['FPC']=conn(y0,0,1)
ports['J1']=conn(y1,GAP,-1)
b0=y0+DEPTH
b1=y1+DEPTH
T=LIP/2
t=WEB/2
strip=(cq.Workplane('YZ',origin=(AX-WIDTH*.5,0,0))
 .moveTo(b0,z0-T).lineTo(b0-TONGUE,z0-T).lineTo(b0-TONGUE,z0-t).lineTo(yc,z0-t)
 .threePointArc((yc-rad-t,zm),(yc,z1+t)).lineTo(b1-TONGUE,z1+t)
 .lineTo(b1-TONGUE,z1+T).lineTo(b1,z1+T).lineTo(b1,z1-T)
 .lineTo(b1-TONGUE,z1-T).lineTo(b1-TONGUE,z1-t).lineTo(yc,z1-t)
 .threePointArc((yc-rad+t,zm),(yc,z0+t)).lineTo(b0-TONGUE,z0+t)
 .lineTo(b0-TONGUE,z0+T).lineTo(b0,z0+T).close().extrude(WIDTH))
ports['FFC40']=strip
assert b0-TONGUE>yc and b1-TONGUE>yc
assert abs((b0-yc)+(b1-yc)+pi*rad-LEN)<1e-8
assert abs(strip.val().Volume()-(LEN*WEB+2*TONGUE*(LIP-WEB))*WIDTH)<1e-6
show(['FFC40 neutral axis',b0-yc,pi*rad,b1-yc,'radius',rad,'inner',rad-t,'tip end clearance',b0-yc-TONGUE,'outer y',yc-rad-t])


# U3 3.00 body enlarged to include 3.445 mm pad spread. C2 and C5 use pad midpoints.
ports['Tiky_U3']=box(11.811,YF-7.62,3.45,3.45,4.65,6,.12)
ports['Tiky_C2']=box(13.56,YF-9.88,1.6,.8,5.1,6,.07)
ports['Tiky_C5']=box(15.4,YF-8.58,.8,1.6,5.1,6,.07)
ports['Tiky_Q1']=box(-15.915,YF-6.295,3.2,3,4.6,6,.18)
# Local top-side pads in GTP. After installation both screen connectors face the mainboard.
# Height 2 mm is a trial keepout only, not an exact latch model.
ports['Tiky_U4']=box(4.4964,YF-4.26219,6.9,3.8,4,6,.18)
ports['Tiky_U5']=box(-4.572,YF-4.072,8.8,3.8,4,6,.18)
# Added component envelopes. These are not solder geometries.
ports['C16']=box(9.10680,-11.54150,1.35,2.05,0,1.5,.08)
ports['C17']=box(15.10680,-11.54150,1.35,2.05,0,1.5,.08)
ports['C2']=box(2.55680,-20.34150,0.8,1.6,0,0.9,.08)
ports['C32']=box(16.60680,-32.14150,3.2,1.6,-3.2,-1.6,.08)
ports['C33']=box(15.70680,-23.00150,1.3,2.0,-2.9000000000000004,-1.6,.08)
ports['C34']=box(12.60680,-24.04150,1.6,3.2,-3.2,-1.6,.08)
ports['C35']=box(12.60680,-29.54150,1.6,3.2,-3.2,-1.6,.08)
ports['C40']=box(24.10680,19.45850,1.6,0.8,-2.5,-1.6,.08)
ports['C41']=box(26.10680,20.15850,0.8,1.6,-2.5,-1.6,.08)
ports['C51']=box(16.60680,-29.39150,3.2,1.6,-3.2,-1.6,.08)
ports['C52']=box(16.60680,-26.64150,3.2,1.6,-3.2,-1.6,.08)
ports['C55']=box(20.60680,1.30850,1.6,0.8,0,0.9,.08)
ports['C56']=box(20.60680,-6.04150,1.6,0.8,0,0.9,.08)
ports['C57']=box(-8.89320,-6.04150,0.8,1.6,0,0.9,.08)
ports['C58']=box(-8.89320,-9.54150,0.8,1.6,0,0.9,.08)
ports['C59']=box(-1.89320,-8.04150,0.8,1.6,0,0.9,.08)
ports['C60']=box(8.10680,-5.54150,1.6,0.8,0,0.9,.08)
ports['C61']=box(1.10680,-7.54150,1.6,0.8,0,0.9,.08)
ports['C65']=box(-24.39320,3.95850,1.6,0.8,0,0.9,.08)
ports['C66']=box(-20.89320,0.95850,1.6,0.8,0,0.9,.08)
ports['C67']=box(-17.39320,3.95850,1.6,0.8,0,0.9,.08)
ports['C68']=box(-13.89320,5.45850,1.6,0.8,0,0.9,.08)
ports['D2']=box(0.05680,-18.59150,2.8,4.6,0,2.5,.08)
ports['L1']=box(5.08080,-17.02150,2.05,1.65,0,1.35,.08)
ports['Q2']=box(-5.39320,-13.54150,2.6,2.9,0,1.15,.08)
ports['R10']=box(-1.89320,-13.54150,1.6,0.8,0,0.9,.08)
ports['R11']=box(4.80680,-23.54150,1.6,0.8,0,0.9,.08)
ports['R12']=box(1.90680,-23.54150,1.6,0.8,0,0.9,.08)
ports['R20']=box(23.10680,14.05850,1.6,0.8,-2.5,-1.6,.08)
ports['R31']=box(20.60680,-0.92500,1.6,0.8,0,0.9,.08)
ports['R32']=box(20.60680,3.47500,1.6,0.8,0,0.9,.08)
ports['R33']=box(20.60680,4.52500,1.6,0.8,0,0.9,.08)
ports['R34']=box(20.60680,-3.12500,1.6,0.8,0,0.9,.08)
ports['R35']=box(20.60680,-2.02500,1.6,0.8,0,0.9,.08)
ports['R36']=box(30.10680,-8.04150,1.6,0.8,0,0.9,.08)
ports['R37']=box(-1.89320,-4.54150,1.6,0.8,0,0.9,.08)
ports['R38']=box(-5.39320,-4.54150,1.6,0.8,0,0.9,.08)
ports['R39']=box(8.10680,-7.54150,1.6,0.8,0,0.9,.08)
ports['R40']=box(-26.89320,-1.04150,0.8,1.6,0,0.9,.08)
ports['R41']=box(-26.89320,-10.04150,0.8,1.6,0,0.9,.08)
ports['R42']=box(-24.39320,6.95850,1.6,0.8,0,0.9,.08)
ports['R43']=box(-24.39320,5.45850,1.6,0.8,0,0.9,.08)
ports['R44']=box(-20.89320,2.45850,1.6,0.8,0,0.9,.08)
ports['R45']=box(-17.89320,6.95850,1.6,0.8,0,0.9,.08)
ports['R46']=box(-13.89320,8.45850,1.6,0.8,0,0.9,.08)
ports['R47']=box(12.10680,18.45850,1.6,0.8,0,0.9,.08)
ports['R48']=box(12.10680,16.95850,1.6,0.8,0,0.9,.08)
ports['U10']=box(22.80680,22.35850,3.0,3.0,-2.6,-1.6,.08)
ports['U13']=box(-5.39320,-7.54150,2.9,3.0,0,1.3,.08)
ports['U14']=box(4.60680,-6.54150,2.95,2.85,0,1.5,.08)
ports['U15']=box(-20.89320,5.45850,2.95,2.85,0,1.5,.08)
ports['U7']=box(12.10680,-11.54150,2.8,2.9,0,1.5,.08)
# Approximated 0.8 mm wire paths. 2.5 mm centreline radii for layout study only.
def coil_lead(start_x,target_y):
 z=-14.25
 radius=2.5
 end_x=21.0068
 a=(start_x,-16.75,z)
 b=(start_x,target_y+radius,z)
 c=(start_x+radius,target_y,z)
 d=(end_x-radius,target_y,z)
 e=(end_x,target_y,z+radius)
 f=(end_x,target_y,-1.60)
 m=radius/(2**.5)
 path=cq.Wire.assembleEdges([cq.Edge.makeLine(a,b),cq.Edge.makeThreePointArc(b,(start_x+radius-m,target_y+radius-m,z),c),
    cq.Edge.makeLine(c,d),cq.Edge.makeThreePointArc(d,(end_x-radius+m,target_y,z+radius-m),e),cq.Edge.makeLine(e,f)])
 show(['wire centreline length',target_y,round(path.Length(),4)])
 return cq.Workplane(cq.Plane(origin=a,normal=(0,-1,0))).circle(.40).sweep(path)
ports['J3_1_wire']=coil_lead(-.85,-30.2415)
ports['J3_2_wire']=coil_lead(.85,-23.0415)
ports['R49']=box(-13.8932,-22.5415,1.6,.8,0,.9,.08)
ports['R50']=box(-16.8932,-22.5415,1.6,.8,0,.9,.08)
ports['U3']=box(-9.365,-23.1795,4.9,3.9,0,1.6,.15)
for i in range(2):
 ports['J8_'+str(i+1)]=disk(.85,-2.65,-1.6,-17.3932+4*i,-20.0415)
ports['NTC_10K']=box(-5,-3,4,9,-3.85,-3.33,.4)
ports['NTC_pair']=cq.Workplane('XY').polyline([(-5.8,-7.5),(-4.2,-7.5),(-4.2,-10),(-13,-18.8),(-15.4,-18.8),(-5.8,-9.2)]).close().extrude(.52).translate((0,0,-3.85))
ports['TS2_100k']=box(4,-1,4,9,-3.85,-3.33,.35)
ports['R51']=box(-.8932,-3.0415,1.6,.8,0,.9,.05)
for r,xx,yy in [('J9',142.25,108),('J10',136.5,118)]:
 for j in range(2):ports[r+'_'+str(j+1)]=disk(.86,-2.5,-1.6,xx+4*j-150.8932,105.4585-yy)
# Recess inside folded cable, no outside opening
upper=upper.cut(disk(41.80,-2,6.35).intersect(box(24,-30,12,12,-2.2,6.40,1)))
# Two staggered rows of radial vents on the rear sidewall
for sign in (-1,1):
 for i,ang in enumerate([46,60,74]):
  for z in [-10.45,-7.65]:
   cut=rot(slot(42,0,z,11,[7.2,8.0,7.2][i],1.20,.58),ang*sign)
   lower=lower.cut(cut)
# Straight clear-volume probe at the 208 degree cable slot, tangent to the board edge.
# 1.0 mm radial x 3.0 mm tangential x 7.0 mm through the parting-line slot.
lead_slot=rot(box(41.10,0,1.0,3,-3.35,3.65,.15),208)
# Short insertion probe at the speaker connector. Not a complete plug model.
spk_slot=rot(box(38.15,0,6.1,4.0,.4,3.35,.2),189.6)

# Open rear access. All screw bosses use one pitch circle. Shoulder defines seam height.
# No holes in PCB. Pilot diameter is a trial value for tapped M1.4, validate coupons first.
upper=upper.cut(disk(3.75,7.1,8.35,3.4068,-12.0415))
# Retain continuous top support under the lens. Give the power button a tactile dot.
key=key.cut(cq.Workplane('YZ',origin=(-45.1,0,.86)).circle(.38).extrude(.41))
angles=(24,124,218,328)
pitch=42.18
screws={}
for ix,ang in enumerate(angles,1):
 def pole(rr,z1,z2):return rot(disk(rr,z1,z2,pitch,0),ang)
 upper=upper.cut(rot(box(41,0,5.8,6.8,-2.6,-.8),ang))
 upper=upper.cut(pole(.575,-2,3.55)).cut(pole(.81,-1,-.52))
 lower=lower.union(rot(box(41.84,0,2.55,6.0,-2.75,-.8,.28),ang))
 lower=lower.union(rot(box(41.22,0,3.1,6.8,-10.98,-4.05,.58),ang))
 lower=lower.cut(pole(.88,-6,1))
 lower=lower.cut(rot(box(43.55,0,6.04,3.3,-18,-5.5,1.64),ang))
 screws['Fix_'+str(ix)]=pole(.70,-5.5,2.5).union(pole(1.30,-6.5,-5.5).edges('<Z').fillet(.21))
 # Threads are represented in simple form. Subtract installed major diameter for interference check only.
 show(['boss',ang,'bore volume',round(upper.intersect(pole(.575,-.79,3.5)).val().Volume(),5)])
# Separate placement torques and fastener geometry from shell manufacturables.
parts={'01_Face':upper,'02_Back':lower,'03_Key':key,'04_Carrier':tray,'05_Foot':foot}
refs={'Panel_body':panel,'Frame':lens,'Display':active,'PCB':board,'Speaker':speaker,'Acoustic_seal':foam,'Mic_seal':foamMic,'QI':coil,'Cell':cell,'Adapter':fpcb,**ports,**adh}
colors={'01_Face':'#DDE5DE','02_Back':'#294341','03_Key':'#FB733C','04_Carrier':'#C5D0D0','05_Foot':'#1A2C2A',
 'Panel_body':'#3B4145','Frame':'#11191C','Display':'#1C343B','PCB':'#1F6465','Speaker':'#252C2E','FFC40':'#F6B656','Flex31':'#F59536','J2_OCN':'#333C40','Panel_port':'#675540','NTC_10K':'#EA632E','NTC_pair':'#EA632E','QI':'#A86042','Adapter':'#31454D','Cell':'#B6BDC2','Mic_seal':'#203B36','Acoustic_seal':'#343A44'}
def rgb(hex):return tuple(int(hex[i:i+2],16)/255 for i in (1,3,5))
data={**parts,**refs,**screws}
assembly=cq.Assembly(name='SORA80_FFC')
for name,p in data.items():
 assert p.val().isValid(),name
 assembly.add(p,name=name,color=cq.Color(*rgb(colors.get(name,'#869396'))))
 if name in parts:
  path=OUT/(name+'.stl')
  assert len(p.solids().vals())==1,(name,len(p.solids().vals()))
  p.val().exportStl(str(path),tolerance=.025,angularTolerance=.10,relative=False)
  mesh=trimesh.load_mesh(path)
  if not mesh.is_watertight:
   # OCC may emit a zero-area triangle at the pole of the revolved thumb dish.
   mesh.update_faces(mesh.nondegenerate_faces(height=1e-9))
   mesh.remove_unreferenced_vertices()
   mesh.export(path)
   mesh=trimesh.load_mesh(path)
  assert mesh.is_volume and mesh.is_watertight and len(mesh.split())==1,name
  show([name,mesh.is_volume,mesh.is_watertight,len(mesh.split()),mesh.extents.round(3).tolist(),round(p.val().Volume(),1)])
# Moving key path. Switch contact is intentional after the nominal free travel.
for q in [i*0.05 for i in range(12)]:
 k=key.translate((q,0,0))
 for static in (upper,lower,board):
  assert not sum(s.Volume() for s in k.intersect(static).solids().vals())>1e-4
show('key travel to 0.55 mm clear')
cq.exporters.export(upper,str(OUT/'Face_FFC.step'))
assembly.export(str(OUT/'SORA80_FFC.step'))
show('STEP ok')
# Static overlap audit including reference envelopes, except intended tangent faces
audit=[]
for (an,a),(bn,b) in itertools.combinations(data.items(),2):
 if not a.val().BoundingBox() or not b.val().BoundingBox():raise ValueError()
 ab=a.val().BoundingBox();bb=b.val().BoundingBox()
 if any(getattr(ab,x+'min')>getattr(bb,x+'max')+1e-5 or getattr(bb,x+'min')>getattr(ab,x+'max')+1e-5 for x in 'xyz'):continue
 overlap=sum(v.Volume() for v in a.intersect(b).solids().vals())
 if an=='01_Face' and bn.startswith('Fix_'):
  show(['nominal thread engagement mm3',bn,round(overlap,4)])
  continue
 if overlap>1e-4:audit.append((an,bn,round(overlap,5)))
show(['intersections',audit])
s=cq.importers.importStep(str(OUT/'SORA80_FFC.step'))
assert s.val().isValid() and len(s.solids().vals())==len(data)
show(['STEP readback',len(s.solids().vals()),len(data),s.val().isValid(),s.val().BoundingBox().zlen])



for r in ('Speaker','01_Face','U14','R10','C59','C61','R37','D2','C16'):
 print('Cap gap',r,round(data['Cap'].val().distance(data[r].val()),5))
for r in ('C55','C56','R32','R31','R36'):
 print('SD gap',r,round(data['SD'].val().distance(data[r].val()),5))

for a,others in [('QI',['02_Back','04_Carrier','Cell']),('04_Carrier',['Cell','02_Back']),('C40',['C41','U10','02_Back','Mic_seal']),('J3_1_wire',['04_Carrier','02_Back','Cell','J3_2_wire','C32','C51','C52']),('J3_2_wire',['04_Carrier','02_Back','Cell','C33','C52'])]:
 for b in others:
  print('clearance',a,b,round(data[a].val().distance(data[b].val()),5))
for name,obj in [('battery-slot',lead_slot),('speaker-pocket',spk_slot)]:
 for k,obj2 in data.items():
  vol=sum(v.Volume() for v in obj.intersect(obj2).solids().vals())
  if vol>1e-4:print('probe-intersection',name,k,round(vol,6))
  if k in ['01_Face','02_Back','PCB','J6']:print('probe clearance',name,k,round(obj.val().distance(obj2.val()),5))

for a,bs in [('TS2_100k',['PCB','J9_2']),('Cell',['J9_1','J10_2','Jack']),('Speaker',['D2','Cap']),('Panel_body',['01_Face','Adapter']),('Cell',['PCB','02_Back','04_Carrier','J8_2']),('NTC_10K',['PCB','04_Carrier']),('Adapter',['01_Face','Cap','ESP','SD'])]:
 for b in bs:show(['gap',a,b,round(data[a].val().distance(data[b].val()),4)])

# Tool clearance for the final operation, with all fitted parts except the current screw.
for j,angle in enumerate(angles,1):
 axis=rot(disk(1.45,-25,-5.501,pitch,0).union(disk(5,-40,-25,pitch,0)),angle)
 hits=[]
 for n,b in data.items():
  if n=='Fix_'+str(j):continue
  if b.val().BoundingBox().zmin>-5.50:continue
  vol=sum(v.Volume() for v in axis.intersect(b).solids().vals())
  if vol>1e-5:hits.append([n,vol])
 show(['driver probe',angle,hits])

for a,b in [('ESP','01_Face'),('ESP','Panel_body'),('Tiky_U4','ESP'),('Tiky_U5','ESP'),('Tiky_C2','Tiky_U3'),('Tiky_C5','Tiky_U3'),('Adapter','Panel_body'),('J1','SD'),('J1','PCB'),('FFC40','SD'),('FFC40','01_Face'),('FFC40','PCB'),('Adapter','Speaker'),('Frame','01_Face')]:
 show(['Tiky gap',a,b,round(data[a].val().distance(data[b].val()),4)])
# Check the new front/back approach paths against the empty front. Rigid volumes only.
for n,step in [('Frame',.5),('Panel_body',.5),('Adapter',-.5),('Tiky_U4',-.5),('Tiky_U5',-.5),('J1',-.5),('Tiky_U3',-.5),('Tiky_Q1',-.5)]:
 vols=[sum(v.Volume() for v in data[n].translate((0,0,i*step)).intersect(upper).solids().vals()) for i in range(21)]
 show(['axial probe',n,max(vols)])
 assert max(vols)<1e-4
assert not audit,audit
# Worst-case screening values. The simplified U-section assumes both slot axes collinear in X.
from itertools import product
checks=[]
for L,delta,H,h0,h1,s0,s1,mo in product((39.75,40.25),(AY-FY-.15,AY-FY+.15),(5.9,6.1),(.70,.80),(.70,.80),(2.90,3.10),(2.90,3.10),(-.10,.10)):
 r=(H-h0-h1)/2
 a=(L-delta-pi*r+s0-s1)/2
 b=L-pi*r-a
 outerY=abs(y0+mo+s0-a-r-.075)
 outerX=AX+.10+10.55*.5
 outside=math.hypot(outerX,outerY)
 checks.append((a,b,r,r-.075,a-5.,a-s0,outside,41.8-.15-outside))
names=['main leg','adapter leg','neutral R','inner R','reinforcement clearance','lower exposed straight','outside radius','wall reserve']
for i,name in enumerate(names):
 arr=[q[i] for q in checks]
 show(['corner range',len(checks),name,round(min(arr),5),round(max(arr),5)])
assert min(q[4] for q in checks)>.26 and min(q[7] for q in checks)>.30 and min(q[3] for q in checks)>2.
# Independent bench access. Probes extend outwards from the mating faces, not through the springs.
for n,y,z,k in [('FPC',y0,z0,1),('J1',y1,z1,-1)]:
 insert=box(AX,y-4,10.85,8,z-.26,z+.26)
 latch=box(AX,y+1.8,12.90,5.6,2.01 if k>0 else 1.50,4.50 if k>0 else 3.99)
 if k>0:other=[q for q in ports if q not in ['J1','FPC','FFC40'] and not q.startswith('Tiky_')]+['PCB']
 else:other=[q for q in ports if q.startswith('Tiky_')]+['Adapter']
 for label,p in [('straight approach',insert),('open latch envelope',latch)]:
  hits=[]
  for j in other:
   if sum(v.Volume() for v in p.intersect(data[j]).solids().vals())>1e-5:hits.append(j)
  show([n,label,'before joining boards',hits])
  assert not hits
# Pre-folded stack translates along Z. Check the front-shell relief and edge clearances without altering the assembly.
for name,lo,hi in [('FFC40',-15,0),('PCB',-15,0),('FPC',-15,0),('USB',-15,0),('SD',-15,0),('PWR',-15,0),('Cap',-15,0),('ESP',-15,0)]:
 probe=data[name];maxvol=0.
 for i in range(lo,hi+1):
  maxvol=max(maxvol,sum(v.Volume() for v in probe.translate((0,0,i)).intersect(upper).solids().vals()))
 show(['rear approach subset',name,'1 mm increments',maxvol])
assert abs(y1+5.20-.35)<1e-7
show(['J1 edge land',y1+5.2,'tip to edge clearance vertical',ENTRY-LIP/2])
show(['Ear + circuit board envelope volume',fpcb.val().Volume()])


# Straight slot gauges only, not flexible screen tails or latch paths.
for src_name,x,width in [('U4',4.4964,5.25),('U5',-4.572,7.05)]:
 gauge=box(x,YF+4.826,width,1.2,3.9,9.70)
 touch=[]
 for n,v in data.items():
  bb=v.val().BoundingBox()
  if bb.zmax<3.9 or bb.zmin>9.70 or bb.ymax<YF+4 or bb.ymin>YF+6: continue
  if sum(s.Volume() for s in gauge.intersect(v).solids().vals())>1e-5:touch.append(n)
 show(['native screen tail slot gauge',src_name,width,'x 1.2',touch])
 assert not touch


# RF antenna is represented by the footprint's silk bounding rectangle in XY only.
eb=data['ESP'].val().BoundingBox()
assert abs(eb.ymax-37.89995)<1e-3 and abs(eb.ymin-12.39901)<1e-3
show(['ESP body XY min max',eb.xmin,eb.xmax,eb.ymin,eb.ymax])
rf=box(-.00020,21.4995+(10.355+15.24)/2,18.002,15.24-10.355,5.99,7.61)
show(['silk band on adapter XY, projected intersection mm2',round(rf.intersect(fpcb).val().Volume()/1.6,5)])
show(['mechanical check only; projected overlap does not measure RF or copper clearance'])
