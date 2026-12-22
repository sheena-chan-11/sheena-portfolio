#!/usr/bin/env bash
# Run from the repository root; requires ffmpeg with libx264/libvpx/libwebp.
# The archived upload is byte-for-byte original. Preserve every source frame,
# the complete desktop and 16:9 frame; do not crop, annotate, cut or speed up.
set -euo pipefail

input=content/sources/step-by-step-refined-prototype-original.mp4
output=public/assets/step-by-step-refined-prototype

# The supplied recording is silent. Optional audio mappings preserve audio
# should the source ever be intentionally replaced with an audible recording.
# One-second GOPs support seeking; MP4 metadata and WebM cues precede media.
ffmpeg -hide_banner -loglevel warning -y -i "$input" \
  -map 0:v:0 -map '0:a?' -c:v libx264 -preset slow -crf 20 \
  -profile:v high -level:v 4.0 -pix_fmt yuv420p \
  -g 30 -keyint_min 15 -sc_threshold 0 -fps_mode passthrough \
  -c:a aac -b:a 160k -map_metadata -1 -movflags +faststart "$output.mp4"

ffmpeg -hide_banner -loglevel warning -y -i "$input" \
  -map 0:v:0 -map '0:a?' -c:v libvpx-vp9 -b:v 0 -crf 30 \
  -deadline good -cpu-used 2 -row-mt 1 -threads 2 -pix_fmt yuv420p \
  -g 30 -fps_mode passthrough -c:a libopus -b:a 128k \
  -map_metadata -1 -cues_to_front 1 "$output.webm"

# Genuine frame 600 at 20.020s: companion's “Let's move!” break prompt.
# Extract by frame number, not approximate keyframe seeking.
ffmpeg -hide_banner -loglevel warning -y -i "$input" \
  -vf "select=eq(n\,600)" -frames:v 1 \
  -map_metadata -1 -c:v libwebp -quality 90 "$output-poster.webp"
