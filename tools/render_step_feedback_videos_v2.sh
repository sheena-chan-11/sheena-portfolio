#!/usr/bin/env bash
# Run from the repository root with ffmpeg (libx264/libvpx/libwebp)
# and ImageMagick. Original uploads are archived byte-for-byte at these paths.
# These short, silent sources have no audio streams. Optional audio mappings
# ensure audio is retained if an archived input is ever intentionally replaced.
set -euo pipefail

home=content/sources/step-by-step-feedback-01-v2-original.mp4
timer=content/sources/step-by-step-feedback-02-v2-original.mp4
out=public/assets/step-by-step-testing
timer_poster="$(mktemp --suffix=.webp)"
trap 'rm -f "$timer_poster"' EXIT

# 01: remove only source pillarboxes, retaining the desktop, full application,
# menu bar, Dock, and final application-minimization animation.
# 02: top-right desktop detail, with the exact 112:69 before-image aspect.
# exact=1 avoids chroma-alignment rounding of the odd 621px source crop height;
# the final output is even-sized yuv420p. The entire popup and cursor path fit.
for number in 01 02; do
  input="$home"
  filter='crop=1728:1080:96:0,setsar=1'
  if [[ "$number" == 02 ]]; then
    input="$timer"
    filter='crop=1008:621:816:0:exact=1,scale=896:552:flags=lanczos,setsar=1'
  fi
  ffmpeg -hide_banner -loglevel warning -y -i "$input" \
    -map 0:v:0 -map '0:a?' -vf "$filter" \
    -c:v libx264 -preset slow -crf 18 -profile:v high -level:v 4.1 \
    -pix_fmt yuv420p -g 30 -keyint_min 15 -sc_threshold 0 \
    -fps_mode passthrough -c:a aac -b:a 160k \
    -map_metadata -1 -movflags +faststart "$out-$number-after-v2.mp4"
  ffmpeg -hide_banner -loglevel warning -y -i "$input" \
    -map 0:v:0 -map '0:a?' -vf "$filter" \
    -c:v libvpx-vp9 -b:v 0 -crf 26 -deadline good -cpu-used 2 \
    -row-mt 1 -threads 2 -pix_fmt yuv420p -g 30 \
    -fps_mode passthrough -c:a libopus -b:a 128k \
    -map_metadata -1 -cues_to_front 1 "$out-$number-after-v2.webm"
done

# Genuine source frames; only the 02 poster receives a presentation annotation.
# Requested timestamps resolve to frame 54 (1.8018s) and frame 6 (0.2002s).
ffmpeg -hide_banner -loglevel warning -y -ss 1.8 -i "$home" \
  -vf 'crop=1728:1080:96:0,setsar=1' -frames:v 1 \
  -c:v libwebp -quality 90 "$out-01-after-v2-poster.webp"
ffmpeg -hide_banner -loglevel warning -y -ss 0.2 -i "$timer" \
  -vf 'crop=1008:621:816:0:exact=1,scale=896:552:flags=lanczos,setsar=1' \
  -frames:v 1 -c:v libwebp -quality 92 "$timer_poster"
# The real "Next Break · in 45 mins" label occupies approximately
# output x=354..482, y=6..22. The arrow ends just below it at (420,30).
# Video pixels are never annotated; the widget opens naturally during playback.
convert "$timer_poster" -fill none -stroke white -strokewidth 8 \
  -draw "path 'M 230,147 C 300,145 330,70 420,30' path 'M 398,29 L 420,30 L 408,50'" \
  -stroke '#6E3BC1' -strokewidth 4 \
  -draw "path 'M 230,147 C 300,145 330,70 420,30' path 'M 398,29 L 420,30 L 408,50'" \
  -quality 90 "$out-02-after-v2-poster.webp"
