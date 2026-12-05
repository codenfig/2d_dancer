# Tomorrow in a Dressing Gown

A 2D animated music video that follows a dancer from a moonlit bedroom through a quiet street and kitchen to a rooftop at sunrise. The dancer’s steps, sleeves, and gown move to a beat estimated from the supplied recording. The mouth animation is stylized and follows the music’s energy.

- [View a still frame](preview.png)

The finished video is 1280 × 720 at 24 fps and runs for roughly 3 minutes 10 seconds.

## Street-walk lyric edition

The [street-walk cut](street_walk/README.md) follows the singer along one continuous street, with karaoke lyrics and illustrated thought bubbles.

## Cinematic lyric edition

The [revised cut](realistic/README.md) adds textured backgrounds, softer shadows, and karaoke lyrics.

## Assemble and play the finished video

From a checkout of this repository, run:

```bash
bash assemble_video.sh
```

The script joins the committed video parts and verifies the MP4 against its SHA-256 checksum. Open `Tomorrow_in_a_Dressing_Gown.mp4` in your video player.

## Render locally

Install Python 3.10 or newer and FFmpeg with the H.264 encoder enabled. From the repository directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python render.py
```

The script uses the included `song.mp3` and writes `Tomorrow_in_a_Dressing_Gown.mp4`. Use `--song /path/to/track.mp3` to choose another audio source or `--still 3 --output preview.png` to render a single frame.
