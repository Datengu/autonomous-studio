# Native master quality experiment

This branch is opt-in and not merged. Keep already scheduled/published videos unchanged.

## Local evidence
Source: the existing v0.18 Pulse/Venom 1080x1920, 60 fps, 27.583333s MP4. Video stream bitrate 1,428,106 bps. Audio stream measured 79,121 bps (128k target). Extracted seconds 8–10 losslessly to FFV1 (120 decoded frames); re-encoded identical reference to H264/yuv420p with fast CRF16 or slow CRF11. Frame counts all 120; aligned by frame number before comparison.
- fast CRF16: 383555 bytes; SSIM 0.999378; PSNR 52.450842 dB.
- slow CRF11: 608289 bytes; SSIM 0.999707; PSNR 56.985826 dB.
- Secondary illustrative delivery encode (720x1280 at 30 fps, 900 kbps H264 cap/target): SSIM 0.990003 vs 0.990098 relative to scaled decoded source. This is NOT a measured TikTok encoding profile or actual TikTok stream. Two-second sample, no claim of generalization or visible improvement. Re-encoding previously compressed frames cannot restore lost detail.

## Master candidate
1080x1920, 60 fps output; 2160x3840 internal UI canvas; arena 2700x2700 for 600 logical display width (3x final 900 pixel board), each surface downsampled once with Lanczos. Preserve layout, combat and sound generation; slow CRF11 H264, 256k AAC target, explicit BT.709 conversion/range. Legacy draft and production defaults unchanged. Master currently single-renderer only. No change to combat/probability source.

Local exact helper and tests: export_quality.py f3b90639a1acc36b722531081ec0795ce13fa729, test_export_quality.py a4ee25e85fe06100211199d9b80e0eeed055121e. Four tests passed (geometry, composition, settings); synthetic three-frame FFmpeg smoke passed H264 1080x1920 60fps and AAC/full decode. No full simulation render test: current container cannot clone or download repo and earlier local source directory is absent. Renderer integration was edited via connector and has not been executed. Do not label the proxy or smoke video as new simulation footage.

## Native comparison commands (from bounce-arena on this branch, Linux dependencies)
```sh
python -m unittest -v test_export_quality
python render_minimal.py 35031 Pulse Venom control.mp4 500 42.5 --quality production --presentation vivid --left 28 --win-chances --chapter 'ARENA DUEL / 02'
python render_minimal.py 35031 Pulse Venom master.mp4 500 42.5 --quality master --presentation vivid --left 28 --win-chances --chapter 'ARENA DUEL / 02'
```
Compare same-frame detail and audio, check frame counts/result, decoded metadata, full playback and production time. Do not upload duplicate battles publicly for comparison. Inspect actual TikTok playback of already published video; private/local test of a fresh pair if needed. Only adopt master settings after full native export and meaningful visible benefit relative to cost. Main branch and scheduled posts remain untouched. No spend.
