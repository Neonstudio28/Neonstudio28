
import sys, math, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'sprite_stacking'))
import numpy as np
from PIL import Image
import views_to_slices as vts

ROOT=Path(__file__).resolve().parents[1]
PROFILE_SRC=ROOT/'assets'/'profile-src'

GRASS=(45,80,35);GRASS_HI=(84,118,49);GRASS_SH=(22,49,29);MOSS=(66,96,43)
EARTH=(62,45,31);STONE=(100,101,84);STONE_HI=(154,149,114)
BARK=(91,50,31);BARK_HI=(139,78,45);BARK_SH=(43,25,19)
PINK=(211,126,111);PINK_HI=(244,205,190);PINK_SH=(177,91,82)
LEAF=(61,112,54);LEAF_HI=(133,169,65);LEAF_SH=(28,70,42)
WARM=(169,137,65)

def load_strip(path,count):
    im=np.array(Image.open(path).convert('RGBA'))
    h=im.shape[0];w=im.shape[1]//count
    return np.stack([im[:,i*w:(i+1)*w,:] for i in range(count)],axis=0)

def rescale_z(vol,newh):
    idx=np.rint(np.linspace(0,vol.shape[0]-1,newh)).astype(int)
    return vol[idx].copy()

def trim_xy(vol):
    occ=vol[...,3]>0
    if not occ.any():return vol
    ys,xs=np.nonzero(occ.any(axis=0))
    return vol[:,ys.min():ys.max()+1,xs.min():xs.max()+1]

def scale_xy(vol,fx,fy):
    zc,L,W=vol.shape[:3];nw=max(1,round(W*fx));nl=max(1,round(L*fy))
    out=np.zeros((zc,nl,nw,4),dtype=np.uint8)
    for z in range(zc):out[z]=np.array(Image.fromarray(vol[z]).resize((nw,nl),Image.Resampling.NEAREST))
    return trim_xy(out)

def insert_center(world,part,cx,cy,z0):
    zc,L,W=part.shape[:3]
    x0=int(round(cx-(W-1)/2));y0=int(round(cy-(L-1)/2))
    z1=min(world.shape[0],z0+zc);zc=max(0,z1-z0)
    if zc<=0:return
    part=part[:zc]
    sx0=max(0,-x0);sy0=max(0,-y0)
    sx1=min(W,world.shape[2]-x0);sy1=min(L,world.shape[1]-y0)
    if sx1<=sx0 or sy1<=sy0:return
    target=world[z0:z0+zc,y0+sy0:y0+sy1,x0+sx0:x0+sx1]
    piece=part[:,sy0:sy1,sx0:sx1]
    mask=piece[...,3]>0
    target[mask]=piece[mask]

def paint_ball(arr,x,y,z,r,col):
    Z,L,W=arr.shape[:3]
    for zz in range(max(0,int(z-r)),min(Z,int(z+r)+1)):
     for yy in range(max(0,int(y-r)),min(L,int(y+r)+1)):
      for xx in range(max(0,int(x-r)),min(W,int(x+r)+1)):
       if (xx-x)**2+(yy-y)**2+(zz-z)**2<=r*r:
        arr[zz,yy,xx,:3]=col;arr[zz,yy,xx,3]=255

def paint_tube(arr,p0,p1,r,col,hi=None):
    a=np.array(p0,float);b=np.array(p1,float);steps=max(2,int(np.linalg.norm(b-a)*2.5))
    for i in range(steps+1):
      p=a+(b-a)*i/steps
      shade=hi if i%5==0 else (tuple(max(0,int(c*.65)) for c in col) if i%7==0 else col)
      paint_ball(arr,p[0],p[1],p[2],r,shade)

def inside_island(x,y,W,L,inset=0):
    cx=(W-1)/2;cy=(L-1)/2
    nx=abs((x-cx)/(W/2-7-inset));ny=abs((y-cy)/(L/2-7-inset))
    return nx**4+ny**4<=1

def add_ground(arr):
    Z,L,W=arr.shape[:3]
    yy,xx=np.mgrid[0:L,0:W]
    # squarish floating island with rounded corners and stepped underside
    for z in range(7):
      inset=(6-z)*1.1
      cx=(W-1)/2;cy=(L-1)/2
      nx=np.abs((xx-cx)/(W/2-7-inset));ny=np.abs((yy-cy)/(L/2-7-inset))
      mask=(nx**4+ny**4<=1)
      noise=(xx*13+yy*7+z*5)%19
      col=np.zeros((L,W,3),dtype=np.uint8);col[:]=(76,65,43) if z>=4 else EARTH
      col[noise==0]=(43,33,27);col[noise==5]=(89,64,40)
      arr[z,:,:,3][mask]=255;arr[z,:,:,:3][mask]=col[mask]
    # blocky stone rim, with vertical seam pixels
    cx=(W-1)/2;cy=(L-1)/2
    nx=np.abs((xx-cx)/(W/2-7));ny=np.abs((yy-cy)/(L/2-7))
    outer=nx**4+ny**4<=1
    nx2=np.abs((xx-cx)/(W/2-11));ny2=np.abs((yy-cy)/(L/2-11))
    inner=nx2**4+ny2**4<=1
    rim=outer&~inner
    for z in range(3,8):
      arr[z,:,:,3][rim]=255
      brick=((xx//8)+(yy//6)+z)%3
      arr[z,:,:,:3][rim]=np.where((brick[...,None]==0),(76,69,55),(96,84,62))[rim]
    # grass top: broad smooth moss patches plus fine pixel grain
    cell=(xx//4*37+yy//4*17)%23;grain=(xx*31+yy*13)%17
    grass=np.zeros((L,W,3),dtype=np.uint8);grass[:]=GRASS
    grass[(cell<6)|(grain<2)]=GRASS_HI
    grass[(cell>17)|(grain>14)]=GRASS_SH
    grass[((xx//7+yy//5)%11==0)]=MOSS
    top=outer
    arr[7,:,:,3][top]=255;arr[7,:,:,:3][top]=grass[top]
    # cool contact shadow below canopy and warm lantern pool
    shadow=((xx-78)/46)**2+((yy-50)/28)**2<1
    arr[7,:,:,:3][shadow&top]=(arr[7,:,:,:3][shadow&top]*.68).astype(np.uint8)
    glow=((xx-29)/16)**2+((yy-73)/11)**2<1
    arr[7,:,:,:3][glow&top]=np.clip(arr[7,:,:,:3][glow&top]*.75+np.array(WARM)*.35,0,255).astype(np.uint8)
    # winding stepping stones with individual rims, chips, and highlight pixels
    stones=[(80,96,9,4),(78,87,8,4),(75,78,8,4),(72,69,7,4),(68,60,7,3),(64,52,6,3)]
    for cx0,cy0,rx,ry in stones:
      for y in range(cy0-ry-1,cy0+ry+2):
       for x in range(cx0-rx-1,cx0+rx+2):
        if 0<=x<W and 0<=y<L and ((x-cx0)/rx)**2+((y-cy0)/ry)**2<=1:
         arr[7,y,x,:3]=(61,62,52);arr[7,y,x,3]=255
         c=STONE_HI if (x+y)%5==0 else STONE
         if (x*7+y*11)%13==0:c=(74,75,63)
         arr[8,y,x,:3]=c;arr[8,y,x,3]=255
    # faceted rocks with shaded lower lips
    for cx0,cy0,rx,ry,rz in [(22,78,7,5,5),(132,68,8,6,5),(116,29,6,5,4),(24,31,5,4,4),(103,91,5,4,3),(145,87,5,4,3)]:
      for z in range(7,7+int(rz*1.6)):
       zz=z-7;scale=max(.25,1-zz/max(1,rz*1.4))
       for y in range(cy0-int(ry*scale),cy0+int(ry*scale)+1):
        for x in range(cx0-int(rx*scale),cx0+int(rx*scale)+1):
         if 0<=x<W and 0<=y<L and ((x-cx0)/(rx*scale+.1))**2+((y-cy0)/(ry*scale+.1))**2<=1:
          c=(142,143,116) if z>=7+rz and y<cy0 else ((91,96,84) if (x+y+z)%4 else (54,60,52))
          arr[z,y,x,:3]=c;arr[z,y,x,3]=255
    # dense fallen blossoms, especially below the spreading crown and along path edges
    for i in range(230):
      x=18+(i*41)%134;y=18+(i*29)%79
      if arr[7,y,x,3] and (((x-78)/62)**2+((y-48)/34)**2<1.15 or i%7==0):
       c=PINK_HI if i%4==0 else (PINK if i%3 else PINK_SH)
       arr[8,y,x,:3]=c;arr[8,y,x,3]=255
       if i%5==0 and x+1<W:arr[8,y,x+1,:3]=c;arr[8,y,x+1,3]=255
    # fine grass blades/moss shoots
    for i in range(280):
      x=14+(i*43)%142;y=14+(i*31)%88
      if arr[7,y,x,3] and arr[8,y,x,3]==0:
       h=1+(i%3);c=LEAF_HI if i%4==0 else LEAF
       for dz in range(h):arr[8+dz,y,x,:3]=c;arr[8+dz,y,x,3]=255

def add_tree_trunk(arr,base_x,base_y,crown_x,crown_y):
    # strongly leaning gnarled trunk, matching the reference composition more closely
    pts=[(base_x,base_y,7),(base_x-3,base_y-2,13),(base_x+2,base_y-7,20),(base_x+10,base_y-12,27),(crown_x-7,crown_y+4,33)]
    for a,b,r in zip(pts,pts[1:],(3.4,3.0,2.6,2.15)):
      paint_tube(arr,a,b,r,BARK,hi=BARK_HI)
    # roots visibly gripping the ground
    for p1,r in [((base_x-15,base_y+7,7),1.7),((base_x+13,base_y+6,7),1.6),((base_x-10,base_y-9,7),1.5),((base_x+10,base_y-8,7),1.4),((base_x-3,base_y+13,7),1.3)]:
      paint_tube(arr,(base_x,base_y,9),p1,r,BARK_SH,hi=BARK)
    # long limbs spreading through the crown
    start=(crown_x-7,crown_y+4,30)
    for p1,r in [((crown_x-35,crown_y-4,39),1.55),((crown_x+31,crown_y-7,40),1.55),((crown_x+38,crown_y+8,37),1.25),((crown_x-29,crown_y+11,36),1.2),((crown_x+3,crown_y-20,42),1.1),((crown_x-5,crown_y+18,38),1.0)]:
      paint_tube(arr,start,p1,r,BARK,hi=BARK_HI)
      paint_tube(arr,p1,(p1[0]+(5 if p1[0]>crown_x else -5),p1[1],p1[2]+2),max(.6,r*.55),BARK_SH,hi=BARK)
    # bark striations and moss pixels
    for z in range(9,32):
      u=(z-9)/23;x=int(round(base_x+(crown_x-7-base_x)*u+math.sin(z*.7)*1.4));y=int(round(base_y+(crown_y+4-base_y)*u))
      for dx,dy,c in [(-2,0,BARK_HI),(2,0,BARK_SH),(-1,1,BARK_HI),(1,-1,BARK_SH)]:
       xx=x+dx;yy=y+dy
       if 0<=xx<arr.shape[2] and 0<=yy<arr.shape[1] and arr[z,yy,xx,3]:arr[z,yy,xx,:3]=c
      if z%5==0 and arr[z,y,x,3]:arr[z,y,x,:3]=(75,111,52)

def add_fern(arr,cx,cy,size=1):
    for j,(vx,vy) in enumerate([(1,.1),(-1,.1),(.5,.8),(-.5,.8),(.2,-1),(-.2,-1)]):
      for t in range(5+size):
       x=int(round(cx+vx*t));y=int(round(cy+vy*t));z=8+t//3
       if 0<=x<arr.shape[2] and 0<=y<arr.shape[1]:
        arr[z,y,x,:3]=LEAF_HI if t>3 else LEAF;arr[z,y,x,3]=255


def add_backdrop(arr):
    # dark blue-green theatrical depth plane behind the bamboo, thin enough to remain a sprite-stacked object
    Z,L,W=arr.shape[:3]
    for z in range(8,66):
      fade=(z-8)/58
      for x in range(13,W-13):
        stripe=(x//3)%2
        noise=(x*17+z*11)%13
        # distant vertical fibres dissolve upward rather than ending in a rectangular slab
        if z>54 and ((x*29+z*17)%100)/100 > max(0,(66-z)/12):continue
        if ((x*19+z*7)%29)==0:continue
        base=np.array((8+int(7*fade),28+int(13*fade),31+int(9*fade)),dtype=np.uint8)
        if stripe:base=(base*.72).astype(np.uint8)
        if noise==0:base=np.clip(base+16,0,255).astype(np.uint8)
        for y in (11,12):
          if arr[z,y,x,3]==0:arr[z,y,x,:3]=base;arr[z,y,x,3]=255

def paint_chain(arr,pts,r0,r1,col=BARK,hi=BARK_HI):
    if len(pts)<2:return
    lengths=[]
    total=0
    for a,b in zip(pts,pts[1:]):
      d=np.linalg.norm(np.array(b,float)-np.array(a,float));lengths.append(d);total+=d
    pos=0
    for seg,(a,b,d) in enumerate(zip(pts,pts[1:],lengths)):
      u0=pos/max(total,1);u1=(pos+d)/max(total,1);r=r0+(r1-r0)*(u0+u1)/2;pos+=d
      paint_tube(arr,a,b,max(.45,r),col,hi=hi)

def chain_points(pts,count,bias_outer=False):
    pts=np.array(pts,float);seg=np.linalg.norm(pts[1:]-pts[:-1],axis=1);cum=np.r_[0,np.cumsum(seg)];total=cum[-1]
    out=[]
    for i in range(count):
      u=(i+0.5)/count
      if bias_outer:u=.28+.72*u
      d=u*total;j=np.searchsorted(cum,d,side='right')-1;j=min(j,len(seg)-1)
      t=(d-cum[j])/max(seg[j],1e-6);out.append(tuple(pts[j]+(pts[j+1]-pts[j])*t))
    return out

def blossom(arr,x,y,z,rng,large=False):
    if not(0<=z<arr.shape[0] and 0<=y<arr.shape[1] and 0<=x<arr.shape[2]):return
    roll=rng.random()
    c=PINK_HI if roll<.25 else (PINK if roll<.78 else PINK_SH)
    offsets=[(0,0,0)]
    if rng.random()<.54:offsets += [(1,0,0),(-1,0,0),(0,0,1),(0,0,-1)]
    if rng.random()<.32:offsets += [(0,1,0),(0,-1,0)]
    if large and rng.random()<.55:offsets += [(1,0,1),(-1,0,-1)]
    for dx,dy,dz in offsets:
      xx=int(x+dx);yy=int(y+dy);zz=int(z+dz)
      if 0<=zz<arr.shape[0] and 0<=yy<arr.shape[1] and 0<=xx<arr.shape[2]:
        shade=tuple(max(0,min(255,int(cc*(0.86+rng.random()*.22)))) for cc in c)
        arr[zz,yy,xx,:3]=shade;arr[zz,yy,xx,3]=255

def blossom_cluster(arr,center,spread,seed,count=None):
    rng=np.random.default_rng(seed)
    n=count or int(8+spread*4)
    cx,cy,cz=center
    for i in range(n):
      # clustered but intentionally discontinuous: individual blossoms rather than a solid mass
      dx=(rng.random()*2-1)*spread
      dy=(rng.random()*2-1)*spread*.42
      dz=(rng.random()*2-1)*spread*.72
      if dx*dx+dz*dz>spread*spread*1.15:continue
      blossom(arr,int(round(cx+dx)),int(round(cy+dy)),int(round(cz+dz)),rng,large=spread>2.5)


def add_reference_blossoms(arr):
    # Compact blossom field derived from the supplied high-detail target. Keeping the
    # extracted coordinates instead of the source image makes the build reproducible
    # without publishing the reference artwork itself.
    data=json.loads((PROFILE_SRC/'cherry-blossom-cells.json').read_text())
    for x,z,density,bright in data:
      if not (0<=x<arr.shape[2] and 0<=z<arr.shape[0]):continue
      if bright>205:c=np.array((244,205,190),dtype=np.uint8)
      elif bright>175:c=np.array((232,165,149),dtype=np.uint8)
      elif bright>145:c=np.array((211,126,111),dtype=np.uint8)
      else:c=np.array((177,91,82),dtype=np.uint8)
      y=49+((x*17+z*31)%7)-3
      arr[z,y,x,:3]=c;arr[z,y,x,3]=255
      if density>42:
        petals=[(1,0,0),(-1,0,0),(0,0,1)]
        if density>68:petals.append((0,0,-1))
        for dx,dy,dz in petals:
          xx=x+dx;yy=y+dy;zz=z+dz
          if 0<=xx<arr.shape[2] and 0<=yy<arr.shape[1] and 0<=zz<arr.shape[0] and arr[zz,yy,xx,3]==0:
            arr[zz,yy,xx,:3]=np.clip(c.astype(int)-10,0,255);arr[zz,yy,xx,3]=255
      if (x*13+z*7)%4==0 and y+1<arr.shape[1]:
        arr[z,y+1,x,:3]=(c.astype(float)*.82).astype(np.uint8);arr[z,y+1,x,3]=255
      if (x*11+z*5)%9==0 and z+1<arr.shape[0]:
        arr[z+1,y,x,:3]=np.clip(c.astype(int)+10,0,255);arr[z+1,y,x,3]=255

def add_sparse_cherry_tree(arr):
    # theatrical shallow-depth cherry tree: thick gnarled trunk, exposed arching limbs,
    # and hundreds of separate blossoms so the centre of the diorama remains open.
    trunk=[(54,64,7),(51,61,13),(55,58,21),(61,55,30),(66,53,38)]
    paint_chain(arr,trunk,4.1,2.35,BARK,BARK_HI)
    # asymmetrical roots gripping the island
    roots=[
      [(53,63,9),(39,70,7),(30,73,7)],
      [(54,63,9),(66,70,7),(76,73,7)],
      [(53,62,9),(43,55,7),(35,51,7)],
      [(55,62,9),(67,54,7),(75,50,7)],
      [(52,64,8),(48,75,7),(45,82,7)],
    ]
    for r in roots:paint_chain(arr,r,2.0,.75,BARK_SH,BARK)
    limbs=[
      [(62,55,34),(48,52,40),(33,49,45),(18,46,49)],
      [(63,55,35),(83,52,40),(109,49,44),(145,45,48)],
      [(65,54,37),(75,50,47),(87,47,56),(99,44,62)],
      [(88,51,42),(107,48,52),(123,45,59),(139,43,62)],
      [(59,56,29),(45,53,34),(31,51,38),(22,49,42)],
    ]
    radii=[(2.0,.75),(2.1,.8),(1.65,.6),(1.4,.55),(1.45,.55)]
    for pts,(r0,r1) in zip(limbs,radii):paint_chain(arr,pts,r0,r1,BARK,BARK_HI)
    # fine twigs, mostly reaching outward/upward
    twigs=[]
    seed=17
    for li,pts in enumerate(limbs):
      samples=chain_points(pts,9,bias_outer=True)
      for si,p in enumerate(samples[2:]):
        rng=np.random.default_rng(seed+li*31+si*7)
        lx=int(round((rng.random()*2-1)*7));ly=int(round((rng.random()*2-1)*4));lz=int(round(3+rng.random()*7))
        if li in (0,4):lx-=3
        if li in (1,3):lx+=4
        end=(max(7,min(arr.shape[2]-8,int(p[0]+lx))),max(18,min(arr.shape[1]-18,int(p[1]+ly))),min(arr.shape[0]-8,int(p[2]+lz)))
        twig=[tuple(map(int,p)),end]
        paint_chain(arr,twig,.65,.25,BARK_SH,BARK)
        twigs.append(twig)
    # transfer the target image's irregular individual blossom distribution
    add_reference_blossoms(arr)
    # bark pixel striations and moss flecks along the front of the trunk
    for z in range(9,32):
      u=(z-9)/23;x=int(round(54+(66-54)*u+math.sin(z*.65)*1.6));y=int(round(64+(53-64)*u))
      for dx,dy,c in [(-3,0,BARK_HI),(3,0,BARK_SH),(-1,1,BARK_HI),(1,-1,BARK_SH),(0,2,BARK_HI)]:
        xx=x+dx;yy=y+dy
        if 0<=xx<arr.shape[2] and 0<=yy<arr.shape[1] and arr[z,yy,xx,3]:arr[z,yy,xx,:3]=c
      if z%4==0 and arr[z,y,x,3]:arr[z,y,x,:3]=(74,109,50)

def build_detailed():
    W,L,H=170,116,68
    arr=np.zeros((H,L,W,4),dtype=np.uint8)
    add_ground(arr)
    add_backdrop(arr)
    # continuous high-detail rear bamboo wall, overlapped in depth staggers
    bamboo=scale_xy(load_strip(str(PROFILE_SRC/'bamboo-slices-hi.png'),72),.55,.55)
    bamboo=bamboo.copy();bamboo[...,:3]=np.clip(bamboo[...,:3]*.63+np.array((0,10,13)),0,255)
    bamboo=rescale_z(bamboo,57)
    for cx,cy in [(14,29),(28,17),(45,14),(122,15),(140,18),(156,29),(16,51),(154,51),(104,12),(64,12)]:
      insert_center(arr,bamboo,cx,cy,7)
    # sparse high-detail cherry tree sculpted as exposed limbs plus individual blossoms
    add_sparse_cherry_tree(arr)
    # high-detail carved lantern and cat
    lantern=rescale_z(scale_xy(load_strip(str(PROFILE_SRC/'lantern-slices-hi.png'),56),.88,.88),42)
    insert_center(arr,lantern,29,74,7)
    cat=rescale_z(load_strip(str(PROFILE_SRC/'cat-slices-hi.png'),48),30)
    insert_center(arr,cat,119,73,7)
    for x,y,s in [(46,37,2),(75,28,1),(105,45,2),(35,56,1),(126,84,2),(52,91,1),(18,64,1),(143,43,1)]:add_fern(arr,x,y,s)
    return arr

if __name__=='__main__':
    arr=build_detailed();print('shape',arr.shape,'voxels',int((arr[...,3]>0).sum()))
    im=vts.render_stack_image(arr,20,squash=.75,spacing=1,shadow=False,outline=True)
    im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST).save(str(ROOT/'assets'/'profile'/'cherry-garden-sprite-stack-preview.png'))
    frames=[]
    for a in range(0,360,15):
      fr=vts.render_stack_image(arr,a,squash=.75,spacing=1,shadow=True,outline=True)
      frames.append(fr.resize((fr.width*4,fr.height*4),Image.Resampling.NEAREST))
    frames[0].save(str(ROOT/'assets'/'profile'/'cherry-garden-sprite-stack.webp'),save_all=True,append_images=frames[1:],duration=90,loop=0,quality=86,method=6)
