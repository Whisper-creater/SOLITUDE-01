"""B09 | Encode a checked frame range, then inspect the delivered bitstream.

python scripts/meteor/encode8.py renders/B09/motion concepts/B09/B09.mp4
python scripts/meteor/encode8.py renders/B09/motion renders/B09/clip.mp4 --start 365 --end 432
Requires Python 3.10+, Pillow, imageio-ffmpeg. Paths are relative to the project.
"""
import argparse
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import struct
import subprocess
import sys
import tempfile
import zlib

import imageio_ffmpeg
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = Path(__file__).resolve().parents[2]
FF = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-nostdin', '-loglevel', 'error', '-xerror']
FPS = 24
RATE = 48000
SPF = RATE // FPS
BLACK = 421
THUMB = (400, 225)
PICKS = (1, 50, 76, 77, 93, 112, 113, 145, 180, 181, 215, 246, 265, 276, 285, 300,
         316, 327, 335, 345, 355, 366, 376, 384, 385, 387, 393, 401, 410, 420, 421, 432)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def inspect_png(blob, f):
    """Validate chunks and hash only the image payload, ignoring Blender metadata."""
    check(blob[:8] == b'\x89PNG\r\n\x1a\n' and blob[8:16] == b'\x00\x00\x00\rIHDR', f'F{f} missing PNG header')
    w, h, depth, mode, method, filter_type, interlace = struct.unpack('>IIBBBBB', blob[16:29])
    check(mode == 2 and depth in (8, 16) and not (method or filter_type or interlace),
          f'F{f} expected non-interlaced RGB PNG, 8 or 16 bits per channel')
    check(w > 0 and h > 0 and w * 9 == h * 16, f'F{f} expected 16:9, got {w}x{h}')
    payload = hashlib.sha256()
    black_idat = bytearray()
    view = memoryview(blob)
    offset, count = 8, 0
    while offset + 12 <= len(blob):
        n, typ = struct.unpack_from('>I4s', blob, offset)
        end = offset + n + 8
        check(end + 4 <= len(blob), f'F{f} truncated {typ!r}')
        check(zlib.crc32(view[offset+4:end]) == struct.unpack_from('>I', blob, end)[0],
              f'F{f} CRC mismatch in {typ!r}')
        if typ == b'IDAT':
            count += n
            payload.update(view[offset+8:end])
            if f >= BLACK:
                black_idat.extend(view[offset+8:end])
        offset = end + 4
        if typ == b'IEND':
            check(n == 0, f'F{f} malformed IEND')
            break
    check(count and typ == b'IEND' and offset == len(blob), f'F{f} missing IDAT/IEND or trailing data')
    if f >= BLACK:
        # Every PNG filter maps an all-zero raster to zero residuals, even for 16-bit samples.
        raw = zlib.decompress(black_idat)
        stride = w * 3 * (depth // 8) + 1
        check(len(raw) == stride * h and raw.count(0) - raw[::stride].count(0) == (stride - 1) * h,
              f'F{f} expected pure black in all RGB channels')
    return (w, h, depth), payload.hexdigest()


def audio_filter(frames):
    a, b = (frames.start - 1) * SPF, (frames.stop - 1) * SPF
    return f'aresample={RATE},atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS'


def encode(folder, out, frames, width, sound):
    def read(f):
        return (folder / f'F{f:04}.png').read_bytes()
    first = read(frames.start)
    source, _ = inspect_png(first, frames.start)
    w, h, depth = source
    width = w if width is None else width
    check(0 < width <= w and width % 32 == 0, 'Width must be a multiple of 32, at most the source width')
    height = width * 9 // 16
    cmd = [*FF, '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-threads', '3', '-vcodec', 'png', '-i', 'pipe:0']
    if sound:
        cmd += ['-i', str(sound), '-map', '0:v:0', '-map', '1:a:0', '-af', audio_filter(frames),
                '-c:a', 'aac', '-b:a', '256k', '-ar', str(RATE), '-ac', '2']
    else:
        cmd += ['-map', '0:v:0', '-an']
    cmd += ['-vf', f'scale={width}:{height}:out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1,format=yuv420p',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-g', '24', '-threads:v', '8',
            '-x264-params', 'aq-mode=3:aq-strength=0.76:rc-lookahead=32',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
            '-movie_timescale', str(RATE), '-video_track_timescale', str(RATE), '-movflags', '+faststart',
            '-metadata', 'title=SOLITUDE-01  /  Beyond the Silence  /  B09', str(out)]
    seen, sums = {}, {}
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        try:
            for f in frames:
                blob = first if f == frames.start else read(f)
                dims, digest = inspect_png(blob, f)
                check(dims == source, f'F{f} has {dims}, expected {source}')
                if f < BLACK:
                    check(digest not in seen, f'PNG image payload repeated at F{seen.get(digest)} and F{f}')
                    seen[digest] = f
                sums[f] = hashlib.sha256(blob).hexdigest()
                process.stdin.write(blob)
                if f % 48 == 0 or f == frames.stop - 1:
                    print(f'Checked and queued F{f:04} / F{frames.stop-1:04}', flush=True)
            process.stdin.close()
            check(process.wait() == 0, 'FFmpeg could not encode sequence')
        finally:
            if process.poll() is None:
                process.terminate()
    return {'size': [w, h], 'bits_per_channel': depth, 'unique_before_black': len(seen),
            'png_sha256': sums}, (width, height)


def boxes(stream, limit):
    """Iterate ISO BMFF boxes, including large-size boxes. Skip media by seeking."""
    while stream.tell() < limit:
        pos = stream.tell()
        size, typ = struct.unpack('>I4s', stream.read(8))
        if size == 1:
            size = struct.unpack('>Q', stream.read(8))[0]
        end = pos + size if size else limit
        check(stream.tell() <= end <= limit, 'Malformed MP4 box')
        yield typ, end
        stream.seek(end)


def movie_ticks(path):
    # Check the MP4 presentation timeline, without counting AAC padding samples as runtime.
    with path.open('rb') as fd:
        for typ, end in boxes(fd, path.stat().st_size):
            check(typ != b'mdat', 'moov must precede media for faststart')
            if typ != b'moov':
                continue
            for tag, _ in boxes(fd, end):
                if tag == b'mvhd':
                    version = fd.read(4)[0]
                    fd.seek(16 if version else 8, 1)
                    return struct.unpack('>IQ' if version else '>II', fd.read(12 if version else 8))
    raise ValueError('MP4 movie header missing')


def probe(path, dimensions, frames, sound):
    info = subprocess.run([FF[0], '-hide_banner', '-i', str(path)], capture_output=True).stderr.decode('utf8', 'replace')
    lines = [line.strip() for line in info.splitlines() if 'Stream #' in line]
    check(len(lines) == 1 + bool(sound), str(lines))
    v = next(line for line in lines if 'Video:' in line)
    w, h = dimensions
    check(all(k in v for k in ('Video: h264', f'{w}x{h}', '24 fps', 'yuv420p(tv, bt709')), v)
    if sound:
        check(any('Audio: aac' in line and '48000 Hz, stereo' in line for line in lines), str(lines))
    timescale, duration = movie_ticks(path)
    check(duration * FPS == len(frames) * timescale, f'Incorrect container duration {duration}/{timescale}')
    return {'streams': lines, 'timescale': timescale, 'duration_ticks': duration,
            'duration_seconds': duration / timescale, 'faststart': True, 'fps': FPS, 'size': list(dimensions)}


def frame_picks(frames):
    wanted = set(PICKS).intersection(frames) | {frames.start, frames.stop - 1}
    if len(wanted) < 8:
        wanted.update(round(frames.start + i * (len(frames) - 1) / 7) for i in range(8))
    return sorted(wanted)


def check_video(path, frames):
    # Decode every frame once. Store thumbnails and score only these downsampled frames.
    cmd = [*FF, '-threads', '4', '-i', str(path), '-an', '-filter_threads', '3',
           '-vf', 'scale=%d:%d:flags=area,format=rgb24' % THUMB,
           '-fps_mode', 'passthrough', '-f', 'rawvideo', 'pipe:1']
    size = THUMB[0] * THUMB[1] * 3
    seen, thumbs, metrics = {}, {}, {}
    picks = frame_picks(frames)
    prev = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as p:
        try:
            for f in frames:
                raw = p.stdout.read(size)
                check(len(raw) == size, f'Failed to decode F{f}')
                im = Image.frombytes('RGB', THUMB, raw)
                if f in picks:
                    thumbs[f] = im
                y = im.convert('L')
                peak = max(hi for lo, hi in im.getextrema())
                if f < BLACK:
                    digest = hashlib.sha256(raw).digest()
                    check(peak > 4, f'Unexpected black at F{f}')
                    check(digest not in seen, f'Repeated decoded thumbnail at F{seen.get(digest)} and F{f}')
                    seen[digest] = f
                else:
                    check(peak <= 2, f'F{f} peak RGB {peak}, expected black')
                change = ImageStat.Stat(ImageChops.difference(prev, y)).mean[0] if prev is not None else None
                metrics[f] = {'luma_mean': round(ImageStat.Stat(y).mean[0], 4), 'rgb_max': peak,
                              'difference': round(change, 4) if change is not None else None}
                prev = y
            check(not p.stdout.read(1), 'Decoded extra frames')
            check(p.wait() == 0, 'FFmpeg video decode failed')
        finally:
            if p.poll() is None:
                p.terminate()
    outliers = []
    for f in frames[1:]:
        if f > BLACK:
            break
        d = metrics[f]['difference']
        neighbors = [metrics[g]['difference'] for g in range(f-5, f+6)
                     if g != f and g in frames and frames.start < g < BLACK]
        if not neighbors:
            continue
        typical = statistics.median(neighbors)
        jump = metrics[f]['luma_mean'] - metrics[f-1]['luma_mean']
        if d > max(4, 2.3 * typical) or abs(jump) > 7 or (d < typical * .18 and f < BLACK):
            outliers.append({'frame': f, 'difference': d, 'local_median': round(typical, 4),
                             'luma_step': round(jump, 4)})
    return {'decoded_frames': len(metrics), 'analysis_size': list(THUMB),
            'unique_before_black': len(seen), 'black_frames': len(metrics)-len(seen),
            'review_cuts_or_outliers': outliers, 'per_frame': metrics}, thumbs


def db(x):
    return round(20 * math.log10(x / 32768), 3) if x else None


def check_audio(path, frames, sound):
    def decode(file, filters):
        data = subprocess.check_output([*FF, '-i', str(file), '-vn', *filters,
                                        '-ac', '2', '-ar', str(RATE), '-f', 's16le', 'pipe:1'])
        pcm = array('h', data)
        if sys.byteorder == 'big':
            pcm.byteswap()
        return pcm
    samples = len(frames) * SPF
    target = decode(path, [])
    check(samples <= len(target)//2 < samples+1024, f'Unexpected AAC sample count {len(target)//2}, expected {samples}')
    reference = decode(sound, ['-af', audio_filter(frames)])
    check(len(reference) == samples * 2, 'Source audio does not cover frame range')
    pcm = target[:len(reference)]
    energy = sum(x*x for x in pcm)
    src_energy = sum(x*x for x in reference)
    corr = (sum(x*y for x, y in zip(pcm, reference)) / math.sqrt(energy * src_energy)) if energy and src_energy else None
    if src_energy / len(reference) > 16**2:
        check(corr and corr > .8, f'Check AAC sync against WAV, correlation {corr}')
    metrics = {}
    for i, f in enumerate(frames):
        part = pcm[i*2*SPF:(i+1)*2*SPF]
        metrics[f] = {'peak_dbfs': db(max(map(abs, part))), 'rms_dbfs': db(math.sqrt(sum(x*x for x in part)/len(part)))}
    return {'source': sound.name, 'source_sha256': hashlib.sha256(sound.read_bytes()).hexdigest(),
            'source_start_sample': (frames.start-1) * SPF, 'rate': RATE, 'channels': 2,
            'decoded_samples_per_channel': len(target)//2, 'presentation_samples_per_channel': samples,
            'padding_samples_per_channel': len(target)//2 - samples, 'waveform_correlation_zero_lag': corr,
            'peak_dbfs': db(max(map(abs, pcm))), 'rms_dbfs': db(math.sqrt(energy / len(pcm))),
            'per_frame': metrics}


def font(name, size):
    try:
        return ImageFont.truetype(name + '.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


def contact(path, thumbs, dimensions, frames):
    cols = min(len(thumbs), 4)
    rows = math.ceil(len(thumbs) / cols)
    w, h = THUMB
    gap, top, pad, caption = 12, 77, 26, 34
    width = 2 * pad + cols * (w + gap) - gap
    sheet = Image.new('RGB', (width, top + rows * (h+caption) + pad//2), '#0a1017')
    draw = ImageDraw.Draw(sheet)
    pale, grey, amber = '#deebf7', '#91a8ba', '#f1a65a'
    label, small = font('consolab', 16), font('consola', 15)
    draw.text((pad, 18), 'SOLITUDE-01', pale, font('segoeuib', 26))
    draw.text((pad+184, 25), '/   B09', amber, label)
    if cols > 1:
        draw.text((width-pad, 27), f'{dimensions[0]} x {dimensions[1]}   /   24 FPS   /   {len(frames)/FPS:.3f} s',
                  grey, small, anchor='rt')
    draw.line((pad, 60, width-pad, 60), '#364651')
    for i, (f, thumb) in enumerate(thumbs.items()):
        x = pad + i % cols * (w+gap)
        y = top + i // cols * (h+caption)
        sheet.paste(thumb, (x, y))
        sec, frame = divmod(f-1, FPS)
        draw.text((x, y+h+7), f'F{f:04}', amber, label)
        draw.text((x+w, y+h+9), f'00:{sec:02}:{frame:02}', grey, small, anchor='rt')
    sheet.save(path, quality=94, subsampling=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sequence', type=Path)
    parser.add_argument('output', type=Path)
    audio = parser.add_mutually_exclusive_group()
    audio.add_argument('--silent', action='store_true')
    audio.add_argument('--audio', type=Path, default=Path('concepts/B09/Audio/Mix8.wav'))
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--end', type=int, default=432)
    parser.add_argument('--width', type=int)
    args = parser.parse_args()
    folder = ROOT / args.sequence
    output = ROOT / args.output
    sound = None if args.silent else ROOT / args.audio
    check(1 <= args.start <= args.end <= 432, 'Require 1 <= start <= end <= 432')
    check(folder.is_dir() and output.suffix.lower() == '.mp4', 'Check input directory and .mp4 extension')
    check(not sound or sound.is_file(), f'Missing audio {sound}')
    frames = range(args.start, args.end+1)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='mux8-', dir=output.parent) as td:
        path = Path(td) / output.with_suffix(".mp4").name
        source, dimensions = encode(folder, path, frames, args.width, sound)
        container = probe(path, dimensions, frames, sound)
        video, thumbs = check_video(path, frames)
        audio = check_audio(path, frames, sound) if sound else None
        contact(path.with_suffix('.jpg'), thumbs, dimensions, frames)
        tail = {f: {'rgb_max': video['per_frame'][f]['rgb_max'],
                    'peak_dbfs': audio['per_frame'][f]['peak_dbfs'] if sound else None} for f in frames[-14:]}
        report = {'file': output.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                  'bytes': path.stat().st_size, 'first': args.start, 'last': args.end,
                  'container': container, 'tail': tail, 'contact_frames': list(thumbs),
                  'video': video, 'audio': audio, 'source': source}
        path.with_suffix('.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
        for suffix in ('.mp4', '.jpg', '.json'):
            os.replace(path.with_suffix(suffix), output.with_suffix(suffix))
    print('Verified', output.name, dimensions, video['decoded_frames'], 'frames',
          video['black_frames'], 'black', container['duration_seconds'], 's',
          'AAC 48k stereo' if sound else 'silent', report['bytes'], 'bytes')
    print('Review cuts / local outliers', [e['frame'] for e in video['review_cuts_or_outliers']])
    print('Tail (frame, RGB max, dBFS)', [(k, v['rgb_max'], v['peak_dbfs']) for k, v in tail.items()])


if __name__ == '__main__':
    main()
