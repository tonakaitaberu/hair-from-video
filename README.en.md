# hair-from-video

A Claude Code skill that generates doll-style 3D hair (GLB) from a 360-degree video of a character.

Like a doll wig, the hair has well-defined locks, with fine strands and loose ends layered on top for a soft, fluffy look. It builds the hair only, not the face or body.

[日本語](README.md)

![Doll-style hair built from a video: front, back and tips](docs/hair.jpg)

- Doll-style hair as a GLB, made of locks, three tiers of hair cards, fine hairs and flyaways
- A viewer (Japanese and English) that shows the hair next to the video. Adjust the hairs with sliders and save the result as GLB
- An HTML report of how the hair was built, with intermediate images and measured values

The skill instructions, command output and HTML report are in Japanese.

## Requirements

- Windows, a GPU and Google Chrome
- Python (numpy, scipy, opencv-python) and Node.js 22 or later, available as `python` and `node`
- Claude Code
- A fixed-camera video of one full turn, at least 192 frames long. The pose and hair must not move during the turn

## Install

Run in PowerShell.

```powershell
git clone https://github.com/tonakaitaberu/hair-from-video.git "$HOME\.claude\skills\hair-from-video"
pip install -r "$HOME\.claude\skills\hair-from-video\requirements.txt"
```

## Use

Ask Claude Code and give it the path of the video.

> Build doll-style hair from this 360-degree video: D:\video\turntable.mp4

Claude measures the video, reads the lock edges, builds the hair and checks it. The commands are in [SKILL.md](SKILL.md) (Japanese).

Rendering uses the GPU with the most dedicated memory. To pick another one, set part of its name.

```powershell
$env:HAIR_GPU = "RTX 4060"
```

## How it works

| Stage | What happens | Tools |
|---|---|---|
| Measure | Work out the hair area, camera position and depth | OpenCV, NumPy, SciPy |
| Read | AI reads the lock edges, which become Bézier curves | Claude Code, OpenCV, SciPy |
| Build | Layer locks, cards, fine hairs and flyaways, with color taken from the video | NumPy, SciPy, JavaScript |
| Check | Render from the video's angles and measure the overlap | three.js, Playwright, OpenCV |

## Tested on

One twintail video: 92.5% overlap (IoU) with the video, and 92.4% from angles not used for fitting. Other hairstyles have not been tested.

## License

[MIT-0](LICENSE). Modify, redistribute and sell it freely, with no attribution required. This includes the bundled textures.

The bundled three.js (MIT) and Playwright (Apache 2.0) keep their own licenses. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
