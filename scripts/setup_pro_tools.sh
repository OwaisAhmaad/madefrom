#!/usr/bin/env bash
# Free pro-editing toolkit for MadeFrom (re-run on a fresh machine/sandbox)
set -e
pip install --break-system-packages pedalboard librosa "scenedetect[opencv-headless]" auto-editor noisereduce pyloudnorm moviepy
# Newer FFmpeg with vidstab (stabilization) + libplacebo, kept separate from system ffmpeg
tmp=$(mktemp -d); cd "$tmp"
curl -sL -o ff.tar.xz https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz
tar xf ff.tar.xz; mkdir -p /opt/ffpro; cp ffmpeg-master*/bin/ffmpeg ffmpeg-master*/bin/ffprobe /opt/ffpro/
/opt/ffpro/ffmpeg -hide_banner -filters | grep -c vidstab
