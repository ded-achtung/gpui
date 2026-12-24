# GPUI decoder and Linux clipboard checks

This branch holds the inputs, driver and observations for [the GPUI change](https://github.com/ded-achtung/gpui/commit/670dcc24e6366ce4c8a3f85b613bfce35f4c61ac). It is separate from the change sent for review.

## Peak resident memory

The baseline was TelegramMessenger/gpui at `22da135250715f0c0e81b7ed3586a18571536a45`. Two Compose fixes landed during testing. The PR is based on `71dbd471`, which has the same GPUI decoder, core crate, dependencies and lockfile. The comparison uses the CPU-side `DefaultImageDecoder` on Linux x86_64, glibc 2.39 and Rust 1.100.0. No GPU or desktop is needed for this part. The results describe one decode per process. Other workloads and allocators can have different peaks.

Each process reads an encoded PNG before the call, decodes it and immediately samples `VmHWM` and `VmRSS` in `/proc/self/status` while the result is live. It then verifies frame count, dimensions, straight alpha and every BGRA byte using an independent formula. The 16-bit ramp covers all 65,536 values. The control inputs use RGB8 and grayscale with 16-bit alpha. ABBA order gives four samples per build in two rounds. `peak_kib` is the high-water mark for the whole process. `live_kib` is resident memory after the call. The other fields are diagnostics. Compilation on the same host can affect elapsed time, so no speed or energy claim is made.

Median peak RSS for the 4096 × 4096 cases in [the final run](final.jsonl)

| PNG | Before (KiB) | After (KiB) | Change |
| --- | ---: | ---: | ---: |
| RGB16 | 168,798 | 103,168 | −38.88% |
| RGBA16 | 201,644 | 136,000 | −32.55% |
| RGB8 control | 69,948 | 69,920 | −0.04% |
| LA16 control | 69,888 | 69,888 | 0.00% |

The initial run gave 38.90% and 32.56% reductions for RGB16 and RGBA16. A fresh build of the final decoder gave the table above. The peak drops by about 64 MiB in each wide format. After decode, live RSS was within 1% at this size. The temporary full-frame allocation is the difference.

## Reproduce

Use two checkouts of the GPUI repository with its Linux build dependencies, rustup, Python 3.10+ and GNU coreutils. Start in this evidence directory. The commands below assume the baseline checkout is in `../baseline` and the patched checkout in `../telegram`. The builds can share Cargo's target directory.

```bash
export CARGO_TARGET_DIR="$PWD/target"
timeout 90s python3 inputs.py
bash build.sh ../baseline old
timeout 30s ./old rgb16 256
bash build.sh ../telegram new
timeout 30s ./new rgba16 256
timeout 270s python3 compare.py old new repeat 2
```

The driver writes a fresh `repeat.jsonl`. Choose a new output name for another run. The build script checks the release feature graph for `test-support`, builds the GPUI library with `bench-support`, LTO off and 16 codegen units, then links the standalone driver against it.

For the orientation checks, run the following with the patched library still in the target directory. The link step runs from the GPUI checkout to select its pinned Rust toolchain. Each source is an asymmetric 5 × 3 PNG. The reference uses an independent coordinate map for the eight EXIF orientations of each of RGB16 and RGBA16.

```bash
python3 orientation.py
tools_dir="$PWD"
(cd ../telegram && python3 "$tools_dir/link.py" orientation orientation.rs)
timeout 30s ./orientation
```

## Linux clipboard and file drops

The PR includes portable tests for both branches. To run the X11 case on its own private display, start in either patched GPUI checkout.

```bash
cargo test --locked -p gpui_platform_linux --lib offer_tests
xvfb-run -a bash -c 'export GPUI_TEST_ISOLATED_DISPLAY="$DISPLAY"; cargo test --locked -p gpui_platform_linux --lib invalid_utf8_is_unavailable -- --ignored --test-threads=1'
```

The additional `wayland-wire.patch` exercises the mock compositor found only in the Telegram fork. Apply this test-only patch in a disposable Telegram checkout. Run once before the code change and once after, using a fresh checkout for each.

```bash
tools_dir="$PWD"
cd ../telegram
git apply "$tools_dir/wayland-wire.patch"
cargo test --locked -p gpui_platform_linux --lib file_offer_ -- --test-threads=1
```

The initial client sent serial 0 instead of the enter serial 42, accepted a clipboard URI list as if it were a drag and sent a file request for a text-only drag. With the change, there is one accept with serial 42 for the file drag, no accept for a clipboard selection and no receive or set-actions request for the unsupported offer.
