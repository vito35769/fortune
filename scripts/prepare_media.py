#!/usr/bin/env python3
"""Prepare the four user-supplied landscape videos locally with FFmpeg.

Originals and generated binary assets stay ignored by Git. No personal inputs are read.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCENES = ('home', 'daily', 'weekly', 'monthly')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--ffmpeg', default='ffmpeg', help='FFmpeg executable with libx264 and libwebp')
    cli.add_argument('--input-dir', type=Path, required=True,
                     help='Directory with home.mp4, daily.mp4, weekly.mp4 and monthly.mp4')
    args = cli.parse_args()
    for name in SCENES:
        if not (args.input_dir / f'{name}.mp4').is_file():
            cli.error(f'Missing {name}.mp4')
    cache = ROOT / '.cache/media'
    output = ROOT / 'web/public/assets/scenes'
    cache.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    manifest = {'encoding': 'H.264, 24fps, silent, faststart; desktop 1600x900 / mobile 960x540', 'scenes': []}
    for name in SCENES:
        source = args.input_dir / f'{name}.mp4'
        item = {'name': name, 'source_bytes': source.stat().st_size}
        with tempfile.TemporaryDirectory(dir=cache) as directory:
            for variant, width, crf, rate in [('desktop', 1600, '26', '2400k'), ('mobile', 960, '27', '1000k'), ('poster', 1280, None, None)]:
                suffix = '.webp' if variant == 'poster' else '.mp4'
                temporary = Path(directory) / (variant + suffix)
                command = [args.ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(source)]
                if variant == 'poster':
                    command += ['-frames:v', '1', '-vf', f'scale={width}:-2', '-c:v', 'libwebp', '-quality', '76', '-threads', '2']
                else:
                    command += ['-map', '0:v:0', '-an', '-vf', f'scale={width}:-2:flags=lanczos,fps=24',
                                '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-maxrate', rate,
                                '-bufsize', str(int(rate[:-1]) * 2) + 'k', '-pix_fmt', 'yuv420p',
                                '-profile:v', 'high', '-level', '4.0', '-g', '48', '-keyint_min', '24',
                                '-movflags', '+faststart', '-map_metadata', '-1', '-threads', '2']
                subprocess.run(command + [str(temporary)], check=True)
                target = output / f'{name}-{variant}-{digest(temporary)[:16]}{suffix}'
                temporary.replace(target)
                item[variant] = '/assets/scenes/' + target.name
                item[variant + '_bytes'] = target.stat().st_size
        manifest['scenes'].append(item)
        print(f"{name}: {item['source_bytes']:,} -> desktop {item['desktop_bytes']:,}; mobile {item['mobile_bytes']:,}; poster {item['poster_bytes']:,} bytes", flush=True)
    manifest_path = ROOT / 'web/src/.cache/media-manifest.json'
    manifest_path.parent.mkdir(exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
