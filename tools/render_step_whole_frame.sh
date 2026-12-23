#!/usr/bin/env bash
# Requires FFmpeg with libx264, libvpx-vp9, libwebp, AAC and libopus.
# The archived input is the byte-for-byte user upload. Preserve every frame,
# the full 1920x1080 image (including its existing side bars), and timing.
# No cropping, scaling, retiming, compositing, relabeling, or synthetic audio.
set -euo pipefail

root="$(dirname "$(dirname "$(realpath "${BASH_SOURCE[0]}")")")"
input="$root/content/sources/step-by-step-whole-frame-original.mp4"
output="$root/public/assets/step-by-step-whole-frame"

# This upload has no audio stream. Optional audio mapping retains all source
# audio streams if the archived input is intentionally replaced in the future.
# One-second keyframe intervals support seeking; MP4 moov and WebM cues lead.
ffmpeg -hide_banner -loglevel warning -y -i "$input" \
  -map 0:v:0 -map '0:a?' -c:v libx264 -preset slow -crf 20 -threads 2 \
  -profile:v high -level:v 4.0 -pix_fmt yuv420p \
  -g 30 -keyint_min 15 -sc_threshold 0 -fps_mode passthrough \
  -c:a aac -b:a 160k -map_metadata -1 -movflags +faststart "$output.mp4"

ffmpeg -hide_banner -loglevel warning -y -i "$input" \
  -map 0:v:0 -map '0:a?' -c:v libvpx-vp9 -b:v 0 -crf 30 \
  -deadline good -cpu-used 2 -row-mt 1 -threads 2 -pix_fmt yuv420p \
  -g 30 -fps_mode passthrough -c:a libopus -b:a 128k \
  -map_metadata -1 -cues_to_front 1 "$output.webm"

# Genuine source frame 600, at 20.020 s: the companion's movement-break prompt.
# Exact frame selection avoids approximate keyframe seeking and preserves
# the entire frame in the poster, including menu bar, Dock, and side bars.
ffmpeg -hide_banner -loglevel warning -y -i "$input" \
  -vf "select=eq(n\,600)" -frames:v 1 \
  -map_metadata -1 -c:v libwebp -quality 90 "$output-poster.webp"
