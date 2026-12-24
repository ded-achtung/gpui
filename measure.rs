use gpui::{DefaultImageDecoder, ImageDecodeLimits, ImageDecoder, ImageFormat};
use std::time::Instant;

fn memory() -> (usize, usize, usize, usize) {
    let status = std::fs::read_to_string("/proc/self/status").unwrap();
    let read = |key: &str| {
        status
            .lines()
            .find_map(|s| s.strip_prefix(key))
            .unwrap()
            .split_whitespace()
            .next()
            .unwrap()
            .parse::<usize>()
            .unwrap()
    };
    (
        read("VmHWM:"),
        read("VmRSS:"),
        read("voluntary_ctxt_switches:"),
        read("nonvoluntary_ctxt_switches:"),
    )
}

fn main() {
    let mut args = std::env::args().skip(1);
    let kind = args.next().unwrap();
    let w = args.next().unwrap().parse::<usize>().unwrap();
    let bytes = std::fs::read(format!("{kind}-{w}.png")).unwrap();
    let (_, start_rss, v, nv) = memory();
    let t = Instant::now();
    let image = DefaultImageDecoder
        .decode(
            &bytes,
            Some(&ImageFormat::PNG),
            ImageDecodeLimits::default(),
        )
        .unwrap()
        .unwrap();
    let us = t.elapsed().as_micros();
    let (hwm, rss, v2, nv2) = memory();
    assert_eq!(image.frame_count(), 1);
    assert_eq!(image.size(0).width.0 as usize, w);
    assert_eq!(image.size(0).height.0 as usize, w);
    assert!(!image.is_premultiplied(0));
    let pixels = image.as_bytes(0).unwrap();
    assert_eq!(pixels.len(), w * w * 4);
    for (i, p) in pixels.as_chunks::<4>().0.iter().enumerate() {
        let v = i as u16;
        let v2 = v.wrapping_mul(37).wrapping_add(13);
        let alpha = v.wrapping_mul(3).wrapping_add(129);
        let round = |n: u16| ((n as u32 * 255 + 32767) / 65535) as u8;
        let expect = match kind.as_str() {
            "rgb16" => [round(!v), round(v2), round(v), 255],
            "rgba16" => [round(!v), round(v2), round(v), round(alpha)],
            "rgb8" => [(!v >> 8) as u8, (v2 >> 8) as u8, (v >> 8) as u8, 255],
            "la16" => [round(v), round(v), round(v), round(alpha)],
            _ => unreachable!(),
        };
        assert_eq!(*p, expect, "pixel {i}");
    }
    std::hint::black_box(&image);
    println!(
        "{kind} {w} {us} {hwm} {rss} {start_rss} {} {} {}",
        v2 - v,
        nv2 - nv,
        w * w
    );
}
