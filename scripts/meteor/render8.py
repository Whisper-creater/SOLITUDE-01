"""B09 • resumable PNG sequence. Run only on the saved B09 scene in a new process."""
import bpy,sys,time,os,json,zlib,struct,shutil,hashlib
from pathlib import Path
home=Path(__file__).resolve().parents[2]
s=bpy.context.scene
D=bpy.data
assert bpy.app.background and Path(D.filepath).name=='B09_Meteor.blend'
args=sys.argv[sys.argv.index('--')+1:]
chunk,preset=args[:2]
assert chunk.isascii() and chunk.replace('_','').isalnum()
dst=home/'renders/B09'/chunk;dst.mkdir(exist_ok=True,parents=True)
width,samples,bounces,bits,shutter={
 'draft':(960,7,2,8,0),'motion':(1280,12,2,8,0),'screen':(1920,16,3,16,.17),
 'proof':(3840,24,3,16,.17),'still':(3840,30,3,16,0)}[preset]
settings=s.render
settings.resolution_x=width;settings.resolution_y=width*9//16
settings.resolution_percentage=100;settings.use_sequencer=False
settings.use_persistent_data=True;settings.image_settings.compression=15
settings.image_settings.color_depth=str(bits);settings.dither_intensity=0
s.cycles.max_bounces=bounces;s.cycles.samples=samples;s.cycles.adaptive_min_samples=3 if samples<10 else 5
s.cycles.device='GPU';s.cycles.denoising_use_gpu=True
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.refresh_devices()
for p in prefs.devices:p.use=p.type=='OPTIX'
assert any(p.use for p in prefs.devices)
cameras=[m for m in s.timeline_markers if m.camera]
assert len(cameras)==10 and s.render.fps==24 and s.frame_end==432
assert all(im.packed_file for im in D.images if im.users and im.type not in ('RENDER_RESULT','COMPOSITING'))
assert all(a.sound.packed_file for a in s.sequence_editor.strips if a.type=='SOUND')
cuts={v for m in cameras for v in (m.frame-1,m.frame)}
print('CONFIG',preset,width,samples,bounces,bits,shutter,len(s.objects),'objects',flush=True)
def good(p,f):
 try:
  data=p.read_bytes()
  if data[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>IIBB',data[16:26])!=(width,width*9//16,bits,2):return False
  i=8;buf=bytearray()
  while i+12<=len(data):
   n,k=struct.unpack_from('>I4s',data,i);j=i+8+n
   if zlib.crc32(data[i+4:j])!=struct.unpack_from('>I',data,j)[0]:return False
   if k==b'IDAT' and f>420:buf.extend(data[i+8:j])
   i=j+4
  if f>420:
   raw=zlib.decompress(buf);stride=width*3*(bits//8)+1
   if len(raw)!=width*9//16*stride or raw.count(0)-raw[::stride].count(0)!=(stride-1)*(width*9//16):return False
  return i==len(data) and k==b'IEND'
 except (OSError,ValueError,struct.error,zlib.error):return False
def framefile(f):return dst/f'F{f:04}.png'
seq=[]
for token in args[2:]:
 p=token.split('-')
 seq.extend(range(int(p[0]),int(p[-1])+1))
assert all(1<=f<=432 for f in seq)
finger=hashlib.sha256(Path(D.filepath).read_bytes()).hexdigest()
print('MASTER',finger,flush=True)
for f in seq:
 p=framefile(f)
 if good(p,f):
  print('SKIP',f,flush=True);continue
 assert shutil.disk_usage(dst).free>8*2**30
 start=time.perf_counter()
 s.frame_set(f)
 # Shutter never straddles a camera change, flash, or rig discontinuity.
 settings.use_motion_blur=bool(shutter and f not in cuts and f not in (384,385,386) and f<420)
 if shutter:settings.motion_blur_shutter=shutter
 temp=p.with_name('work_'+p.name)
 settings.filepath=str(temp)
 if f>421 and good(framefile(421),421):shutil.copyfile(framefile(421),temp)
 else:bpy.ops.render.render(write_still=True)
 if not good(temp,f):
  print('RETRY',f,flush=True)
  bpy.ops.render.render(write_still=True)
  assert good(temp,f)
 os.replace(temp,p)
 sec=round(time.perf_counter()-start,4)
 with (dst/'frames.jsonl').open('a',encoding='utf8') as h:
  print(json.dumps(dict(frame=f,sec=sec,bytes=p.stat().st_size,shot=s.camera.name,blur=settings.use_motion_blur,preset=preset,master=finger)),file=h)
 print('DONE',f,sec,p.stat().st_size,flush=True)

