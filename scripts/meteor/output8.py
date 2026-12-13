pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for p in pref.devices:p.use=p.type=='OPTIX'
assert any(p.use for p in pref.devices)
s.cycles.device='GPU';s.render.use_sequencer=False
s.render.resolution_percentage=100;s.render.dither_intensity=0
s.render.resolution_x=1920;s.render.resolution_y=1080
s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
s.render.image_settings.compression=15;s.render.filepath='//frames/B09_'
s.cycles.samples=18;s.cycles.adaptive_min_samples=5;s.cycles.max_bounces=3
s.cycles.denoising_use_gpu=True;s.cycles.transparent_max_bounces=8
s.render.use_motion_blur=False;s.render.motion_blur_shutter=.18
s.render.use_persistent_data=False
for st in list(s.sequence_editor.strips):s.sequence_editor.strips.remove(st)
au=s.sequence_editor.strips.new_sound('Meteor  /  Mix 8  •  48 kHz',str(dst/'Audio/Mix8.wav'),1,1)
au.sound.pack();au.sound.filepath='//Audio/Mix8.wav'
s['B09']='Meteor  /  F1–432 at 24 fps. F385 contact, F421 shutter. See B09 text block.'
for tx in D.texts:
 if 'READ ME' in tx.name:tx.name='Archive  /  '+tx.name
t=D.texts.new('B09  /  READ ME')
t.write('''SOLITUDE-01   /   寂静之外   •   陨石撞击
18 s · 24 fps · 10 cameras · 16-bit RGB · Cycles
F1 贴翼   F77 01 舱板   F113 横移   F181 反打   F219 高位
F250 交会   F293 岩体   F342 接近   F378 撞击   F392 断环
F421–432 黑场    F426 继电器轻响
相机由时间线标记切换。渲染时保留场景当前机位。声音已打包，切换时间线播放可听。
CTRL · Annulus 以 12°/秒匀速旋转。前翼独立。13 集合保存唯一的 01。
14 集合包含陨石与撞击后分离的岩块。
15 集合包含分段断裂和熔滴的运动控制。动作以关键帧和惯性轨迹编排，无外部模拟缓存。
16 集合为摄影机和黑场快门。17 为轮缘背面机构。画面用 F12 检查。
''')
s.frame_set(1)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  v=area.spaces.active;v.camera=s.camera;v.clip_end=5e7;v.overlay.show_overlays=False
  v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=8
  v.shading.type='SOLID';v.shading.color_type='MATERIAL'
bpy.context.view_layer.objects.active=s.camera
if 'save' in args:
 assert 'stub' not in args and all('BLOCKOUT' not in o.name for o in s.objects)
 bpy.ops.wm.save_as_mainfile(filepath=str(dst/'B09_Meteor.blend'),compress=True,relative_remap=False)
if any(arg.isdigit() for arg in args):
 s.render.resolution_x=960;s.render.resolution_y=540
 s.render.image_settings.color_depth='8';s.cycles.samples=6;s.cycles.adaptive_min_samples=3;s.cycles.max_bounces=2;s.render.use_persistent_data=True
 folder=out/args[0];folder.mkdir(exist_ok=True,parents=True)
 for f in [int(i) for i in args if i.isdigit()]:
  s.frame_set(f);s.render.filepath=str(folder/f'F{f:04}.png')
  print('CHECK',s.camera.name,f,flush=True);bpy.ops.render.render(write_still=True)

