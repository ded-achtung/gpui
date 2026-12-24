"""Run ABBA rounds in fresh processes. Record one JSON object per sample."""
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys


def measure(binary, mode, width):
    cmd = ['./' + binary, mode, str(width)]
    row = subprocess.check_output(cmd, timeout=30, text=True).strip().split()
    assert row[:2] == [mode, str(width)], row
    keys = ['us', 'peak_kib', 'live_kib', 'start_kib', 'vol_cs', 'invol_cs', 'pixels']
    metrics = dict(zip(keys, map(int, row[2:]), strict=True))
    assert metrics['pixels'] == width * width
    return metrics


def main():
    before, after, run, rounds = sys.argv[1:]
    os.chdir(Path(__file__).parent)
    cases = [(kind, width) for width in (256, 1024, 4096)
             for kind in ('rgb16', 'rgba16', 'rgb8', 'la16')
             if Path(f'{kind}-{width}.png').is_file()]
    assert len(cases) == 10, 'Run inputs.py first'
    with Path(run + '.jsonl').open('x') as out:
        for kind, width in cases:
            samples = {before: [], after: []}
            for r in range(int(rounds)):
                for build in (before, after, after, before):
                    sample = measure(build, kind, width)
                    record = dict(build=build, kind=kind, width=width, r=r, **sample)
                    print(json.dumps(record), file=out, flush=True)
                    samples[build].append(sample)
            for key in ['peak_kib', 'live_kib', 'us', 'invol_cs']:
                old, new = (median(m[key] for m in samples[b]) for b in (before, after))
                change = f'{(new / old - 1) * 100:+.2f}%' if old else 'n/a'
                print(kind, width, key, old, new, change, flush=True)


if __name__ == '__main__':
    main()
