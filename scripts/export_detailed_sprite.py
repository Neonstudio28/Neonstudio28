import sys, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.insert(0,str(Path(__file__).resolve().parent/'sprite_stacking'))
import numpy as np
from PIL import Image
import make_detailed_sprite_diorama as m
import views_to_slices as vts
from pathlib import Path

def bbox_alpha(im):
    a=np.array(im)[...,3]
    ys,xs=np.nonzero(a)
    if not len(xs):return (0,0,im.width,im.height)
    return (int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1))

arr=m.build_detailed()
print('shape',arr.shape,'voxels',int((arr[...,3]>0).sum()))
# tight stable crop shared by all turntable frames
angles=[20+22.5*i for i in range(16)]
raw=[vts.render_stack_image(arr,a,squash=.75,spacing=1,shadow=False,outline=True) for a in angles]
boxes=[bbox_alpha(im) for im in raw]
x0=max(0,min(b[0] for b in boxes)-5);y0=max(0,min(b[1] for b in boxes)-5)
x1=min(raw[0].width,max(b[2] for b in boxes)+5);y1=min(raw[0].height,max(b[3] for b in boxes)+5)
frames=[]
for im in raw:
    crop=im.crop((x0,y0,x1,y1))
    scale=620/crop.width
    size=(620,max(1,round(crop.height*scale)))
    frames.append(crop.resize(size,Image.Resampling.NEAREST))
frames[0].save(str(Path(__file__).resolve().parents[1]/'assets'/'profile'/'cherry-garden-sprite-stack.webp'),save_all=True,append_images=frames[1:],duration=105,loop=0,quality=82,method=6,exact=False)
# detailed still at the reference-like frontal angle
still=raw[0].crop((x0,y0,x1,y1)).resize(frames[0].size,Image.Resampling.NEAREST)
still.save(str(Path(__file__).resolve().parents[1]/'assets'/'profile'/'cherry-garden-sprite-stack-preview.png'))
# export the actual horizontal slice strip used by sprite-stacking renderers
strip=np.concatenate(list(arr),axis=1)
Image.fromarray(strip).save(str(Path(__file__).resolve().parents[1]/'assets'/'profile'/'cherry-garden-sprite-stack-slices.png'))
# synthesize orthographic projections only for the embedded reference panes in the viewer
def project_alpha(axis):
    # simple silhouette/color projection adequate for viewer metadata panes
    if axis=='top':
        idx=np.argmax(arr[...,3]>0,axis=0);mask=(arr[...,3]>0).any(axis=0)
        out=np.zeros(arr.shape[1:],dtype=np.uint8)
        for y in range(arr.shape[1]):
          for x in range(arr.shape[2]):
            if mask[y,x]:out[y,x]=arr[idx[y,x],y,x]
        return out
    if axis=='front':
        idx=np.argmax(arr[...,3]>0,axis=1);mask=(arr[...,3]>0).any(axis=1)
        out=np.zeros((arr.shape[0],arr.shape[2],4),dtype=np.uint8)
        for z in range(arr.shape[0]):
          for x in range(arr.shape[2]):
            if mask[z,x]:out[z,x]=arr[z,idx[z,x],x]
        return out
    idx=np.argmax(arr[...,3]>0,axis=2);mask=(arr[...,3]>0).any(axis=2)
    out=np.zeros((arr.shape[0],arr.shape[1],4),dtype=np.uint8)
    for z in range(arr.shape[0]):
      for y in range(arr.shape[1]):
        if mask[z,y]:out[z,y]=arr[z,y,idx[z,y]]
    return out
views=[project_alpha('top'),project_alpha('side'),project_alpha('front'),project_alpha('front')]
vts.build_html_viewer(arr,views,Path(__file__).resolve().parents[1]/'assets'/'profile'/'cherry-garden-sprite-stack.html','Neon cherry garden sprite stack')
root=Path(__file__).resolve().parents[1]
print('webp',(root/'assets'/'profile'/'cherry-garden-sprite-stack.webp').stat().st_size,'html',(root/'assets'/'profile'/'cherry-garden-sprite-stack.html').stat().st_size,'size',frames[0].size)
