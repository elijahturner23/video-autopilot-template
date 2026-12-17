#!/bin/bash
# Cloud environment setup script: paste this into the environment's "Setup script" box.
set -e
command -v ffmpeg >/dev/null || (apt-get update -q && apt-get install -y -q ffmpeg)
# The system cryptography/cffi packages are broken for google-auth; install our own copies.
python3 -m pip install -q --ignore-installed cffi cryptography
python3 -m pip install -q faster-whisper "av<16" google-api-python-client google-auth requests
# Pre-download the transcription model so the first run isn't slow.
python3 -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"
# HyperFrames renders the long-form YouTube edits (youtube-edit skill). Pinned version, installed once.
command -v hyperframes >/dev/null || npm install -g -s hyperframes@0.9.83
python3 -m pip install -q numpy
