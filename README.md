# Friendly Robot Trying to Bake Bread

![make.fun bounty](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)
![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/airdropmenn-max/robot-bake-bread/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/airdropmenn-max/robot-bake-bread/reward.svg)

Entry for the [make.fun bounty](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef):
a tiny earnest kitchen robot, dusted in flour and wearing a tilted chef hat
and apron, proudly holds up a hilariously lopsided sourdough loaf — one giant
dome, one collapsed drooping tail — under a hand-painted "FRESH!" sign.

## How it works

`main.py` is a deterministic, stdlib-only Python renderer (no Pillow, no
assets, no network). It draws the scene with span-based primitives —
ellipses, Chaikin-smoothed polygons, capsule strokes, layered alpha shading
and smooth vertical gradients — at 2x supersampling, then box-downsamples to
a 1024x1024 PNG so lettering and silhouettes stay crisp at 300 px.

```bash
python3 main.py            # writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png)
```

The output is byte-identical across runs and independent of the working
directory.

## License

MIT — see [LICENSE](LICENSE).
