#!/usr/bin/env bash
# Render one scene to public/gifs/<name>.gif.  usage: ./render.sh file.py SceneName out-name
set -euo pipefail
cd "$(dirname "$0")"
manim -qm --disable_caching --media_dir media "$1" "$2" >/dev/null
mp4=$(ls -t media/videos/"${1%.py}"/*/"$2".mp4 | head -1)
ffmpeg -y -loglevel error -i "$mp4" -vf "fps=15,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" -loop 0 ../public/gifs/"$3".gif
ls -lh ../public/gifs/"$3".gif | awk '{print $5, $9}'
