#!/usr/bin/env bash
# Run from the repository root with ffmpeg (libx264/libvpx) and ImageMagick.
# WebM muxing can produce new hashes; update HTML cache versions after a rerun.
set -euo pipefail

home=content/sources/step-by-step-feedback-01-original.mp4
timer=content/sources/step-by-step-feedback-02-original.mp4
together=content/sources/step-by-step-feedback-04-original.mp4
out=public/assets/step-by-step-testing
timer_poster="$(mktemp --suffix=.webp)"
trap 'rm -f "$timer_poster"' EXIT

ffmpeg -hide_banner -loglevel warning -y -i "$home" -map 0:v:0 -c:v copy -bsf:v h264_metadata=level=40 -map_metadata -1 -movflags +faststart "$out-01-after.mp4"
ffmpeg -hide_banner -loglevel warning -y -i "$together" -map 0:v:0 -c:v copy -bsf:v h264_metadata=level=40 -map_metadata -1 -movflags +faststart "$out-04-after.mp4"
ffmpeg -hide_banner -loglevel warning -y -i "$timer" -map 0:v:0 -vf 'scale=1920:960:flags=lanczos,setsar=1' -c:v libx264 -preset slow -crf 20 -profile:v high -level:v 4.1 -pix_fmt yuv420p -fps_mode passthrough -video_track_timescale 73800 -map_metadata -1 -movflags +faststart "$out-02-after.mp4"
for number in 01 02 04; do
  ffmpeg -hide_banner -loglevel warning -y -i "$out-$number-after.mp4" -map 0:v:0 -c:v libvpx-vp9 -b:v 0 -crf 32 -deadline good -cpu-used 2 -row-mt 1 -threads 2 -pix_fmt yuv420p -fps_mode passthrough -map_metadata -1 -cues_to_front 1 "$out-$number-after.webm"
done
ffmpeg -hide_banner -loglevel warning -y -ss 8 -i "$home" -frames:v 1 -c:v libwebp -quality 88 "$out-01-after-poster.webp"
ffmpeg -hide_banner -loglevel warning -y -ss 25 -i "$together" -frames:v 1 -c:v libwebp -quality 88 "$out-04-after-poster.webp"
ffmpeg -hide_banner -loglevel warning -y -ss 1 -i "$out-02-after.mp4" -frames:v 1 -c:v libwebp -quality 88 "$timer_poster"
# Poster-only marker: points at the menu-bar countdown; video stays unmodified.
convert "$timer_poster" -fill none -strokewidth 14 -stroke white -draw "path 'M 470,193 C 590,190 715,109 904,65' path 'M 876,87 L 904,65 L 870,57'" -strokewidth 7 -stroke '#6E3BC1' -draw "path 'M 470,193 C 590,190 715,109 904,65' path 'M 876,87 L 904,65 L 870,57'" -quality 90 "$out-02-after-poster.webp"
