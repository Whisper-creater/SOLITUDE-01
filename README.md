# SOLITUDE-01 · 寂静之外

**Beyond the Silence** · B09 Meteor Impact · Blender 5.3.1 · 3840 × 2160 · 24 fps · 18 s

[观看与下载 / Watch & download](https://github.com/Whisper-creater/SOLITUDE-01/releases/tag/v1.0.0) · [4K Blender 工程](project/SOLITUDE-01.blend) · [封面工程](project/Poster.blend)

![SOLITUDE-01 storyboard](art/Index.jpg)

镜头掠过太阳翼。橙色 01 舱板上的划痕闪过，陨石从碎石带中逼近。撞击之后，断开的尾环仍在旋转。

An open sci-fi short made with Blender, Python and Codex. One station, ten cameras, a rotating habitat and a meteor on a collision course. Includes the editable scene, procedural impact rig, original score and render scripts.

## 打开工程 / Open the film

Download the source ZIP from **Code** and extract it. Open **project/SOLITUDE-01.blend** in Blender 5.3.1. Use F12 for a single frame. Textures and stereo sound are packed. No external add-ons or script execution required for the saved scene.

从第 1 帧开始播放。第 93 帧是舱板特写，385 帧撞击，421 帧切黑，426 帧继电器轻响。14 集合含陨石和 24 块分片，15 集合控制分段断裂和抛射。使用关键帧编排，未进行材料强度仿真。场景已打包纹理与声音，图像序列须另行合成音频。

## Rebuild / 从 B07 重建 B09

Tested with Windows, Git Bash, Blender 5.3.1 and NVIDIA OptiX. The scripts start from the included B07 station and create a separate B09 file. Keep hand edits outside concepts/B09/B09_Meteor.blend. The motion preset uses 24 samples maximum, adaptive sampling and a 0.17-frame shutter except at cuts and contact. Allow about 22 GiB free for the sequence and reserve.

~~~bash
export BLENDER_BIN='C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
bash build.sh 93 385
bash build.sh 1-432
python -m pip install Pillow imageio-ffmpeg
python scripts/meteor/encode8.py renders/B09/uhd renders/B09/Film.mp4
~~~

Run again to resume. When changing animation or materials, use a new folder, e.g. `OUTPUT_SET=revision bash build.sh 1-432`, and point the encoder to renders/B09/revision. The encoder expects the locked 432-frame cut with 12 black frames at the end.

- [Station base](concepts/B07/B07_Motion.blend) · [Scene assembly](scripts/meteor/b09.py) · [Meteor](scripts/meteor/rock.py) · [Cameras](scripts/meteor/camera8.py)
- [Score](scripts/finish/score.py) · [Sound design](scripts/horizons/audio8.py) · [Final mix](concepts/B09/Audio/Mix8.wav). The optional audio generators require NumPy. The mix generator writes to concepts/B08/Audio, the historical name of the approved sound mix.
- [Poster](art/Poster.jpg) · [Vector lettering](scripts/finish/lettering.py)

## License / 许可

- Source code and documentation / 代码和文档 — [MIT](LICENSE).
- Original assets including Blender scenes and models, textures, artwork, stills, music, audio and released films / 原创工程、模型、贴图、海报、静帧、音乐、音效及影片 — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([full text](LICENSE-ASSETS.txt)).

Suggested credit / 建议署名  
[SOLITUDE-01 · Beyond the Silence](https://github.com/Whisper-creater/SOLITUDE-01) by Whisper-creater, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Please indicate any changes. 如有修改，请注明。
