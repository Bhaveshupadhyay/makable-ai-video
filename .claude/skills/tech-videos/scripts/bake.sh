#!/bin/bash
# bake.sh PROJECT intro.mp4 [verdict.mp4]: cuts the speaker out so the head pops over the frame, and makes blur.jpg and
# me.jpg. ~1.5 min a clip. LINE=297 is where the frame's top edge crosses a 720x1280 clip: about the middle of the face.
# TALL=1280 keeps the whole clip, needed to show the t-shirt's print (see references/building.md).
set -e; S="$(cd "$(dirname "$0")" && pwd)"; cd "$1"; shift; LINE=${LINE:-297}; TALL=${TALL:-900}; A=edit/assets
[ -x "$S/cutout" ] || swiftc -O "$S/cutout.swift" -o "$S/cutout" 2>/dev/null
for f in "$@"; do c="$(basename "${f%.*}")"; mkdir -p "matte-$c"; r=$(ffprobe -v error -select_streams v -show_entries stream=r_frame_rate -of csv=p=0 "$f")
"$S/cutout" "$f" "matte-$c"
ffmpeg -v error -y -i "$f" -framerate "$r" -i "matte-$c/%04d.png" -filter_complex "[1]format=gray,drawbox=x=0:y=$LINE:w=720:h=$((1280-LINE)):color=white:t=fill[m];[0][m]alphamerge,crop=720:$TALL:0:0,format=yuva420p[f]" -map "[f]" -an -c:v libvpx-vp9 -b:v 0 -crf 24 -row-mt 1 -cpu-used 4 -auto-alt-ref 0 "$A/$c-pop.webm"
ffmpeg -v error -y -i "$f" -an -c:v libx264 -crf 14 -pix_fmt yuv420p "$A/$c.mp4"; done
ffmpeg -v error -y -ss 5 -i "$1" -frames:v 1 -vf "scale=1080:1920,gblur=sigma=70,eq=brightness=-0.12:saturation=1.5:contrast=0.9" $A/blur.jpg
ffmpeg -v error -y -ss 9.2 -i "$1" -frames:v 1 -vf "crop=560:560:105:125,scale=320:320" $A/me.jpg
ls -la $A
