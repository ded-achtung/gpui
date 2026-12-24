"""Link to the GPUI release library from the checkout's pinned Rust toolchain."""
import os
from pathlib import Path
import subprocess
import sys

out = Path(__file__).resolve().parent
root = Path(os.environ['CARGO_TARGET_DIR']) / 'release'
lib = root / 'libgpui.rlib'
assert lib.exists(), lib
source = out / (sys.argv[2] if len(sys.argv) > 2 else 'measure.rs')
flags = ['-Ldependency=' + str(root / 'deps'), '--extern', f'gpui={lib}']
# Support both the traditional deps directory and per-crate build directories.
for path in sorted((root / 'build').glob('**/out')):
    if any(path.glob('*.rlib')) or any(path.glob('*.so')):
        flags.append('-Ldependency=' + str(path))
    for directory in sorted({p.parent for p in path.glob('**/*.a')}):
        flags.append('-Lnative=' + str(directory))

subprocess.run(['rustc', '--edition=2024', '-O', '-C', 'lto=off', '-C', 'codegen-units=16',
                str(source), '-o', str(out / sys.argv[1]), *flags], check=True)
