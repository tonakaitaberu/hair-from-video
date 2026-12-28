# hair-from-video

人物が1周する360度動画から、ドール風の髪の3Dモデル（GLB）を生成するClaude Code用のスキル。

ドールのウィッグのように、まとまった毛束の上に細い毛筋とほつれを重ね、ふんわりした髪に仕上げる。作るのは髪だけで、顔や体は作らない。

[English](README.en.md)

![動画から作ったドール風の髪。前、後ろ、毛先](docs/hair.jpg)

- ドール風の髪のGLB。毛束、3段のヘアカード、細い毛、浮き毛を重ねている
- 動画と並べて見られる比較ビューワ（日本語・英語）。スライダーで毛を調整し、GLBで保存できる
- 作った手順を、途中の画像と実測値つきでまとめたHTML資料

## 必要なもの

- Windows、GPU、Google Chrome
- Python（numpy、scipy、opencv-python）と Node.js 22以上。どちらも `python`、`node` で起動できること
- Claude Code
- カメラを固定し、人物が1周する192コマ以上の動画。途中で姿勢や髪が動くものは使えない

## 入れ方

PowerShellで実行する。

```powershell
git clone https://github.com/tonakaitaberu/hair-from-video.git "$HOME\.claude\skills\hair-from-video"
pip install -r "$HOME\.claude\skills\hair-from-video\requirements.txt"
```

## 使い方

Claude Codeに、動画の場所を添えて頼む。

> この360度動画からドール風の髪を作って　D:\video\turntable.mp4

Claudeが動画の測定、毛束の線の読み取り、組み立て、検査まで進める。コマンドと判断の基準は [SKILL.md](SKILL.md) にある。

描画には、専用メモリが一番多いGPUを使う。別のGPUを使うときは名前の一部を指定する。

```powershell
$env:HAIR_GPU = "RTX 4060"
```

## 仕組み

| 段階 | すること | 使うもの |
|---|---|---|
| 測る | 髪の範囲、カメラの位置、奥行きを計算する | OpenCV、NumPy、SciPy |
| 読む | AIが毛束の縁を読み、ベジェ曲線に直す | Claude Code、OpenCV、SciPy |
| 作る | 毛束、カード、細い毛、浮き毛を重ね、動画から採った色を付ける | NumPy、SciPy、JavaScript |
| 確かめる | 動画と同じ向きで描き、重なりを測る | three.js、Playwright、OpenCV |

## 確かめた範囲

ツインテールの動画1本で、動画との重なり（IoU）は92.5%、輪郭合わせに使わなかった向きで92.4%。ほかの髪型は試していない。

## ライセンス

[MIT-0](LICENSE)。改造、再配布、商用利用は自由で、著作権表示も要らない。同梱のテクスチャも同じ。

同梱しているthree.js（MIT）とPlaywright（Apache 2.0）は、それぞれのライセンスに従う。[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
