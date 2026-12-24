use gpui::{DefaultImageDecoder, ImageDecodeLimits, ImageDecoder, ImageFormat};

fn main() {
    for channels in [3, 4] {
        for tag in 1..=8 {
            let name = format!("orientation-{channels}-{tag}");
            let compressed = std::fs::read(format!("{name}.png")).unwrap();
            let expected = std::fs::read(format!("{name}.bgra")).unwrap();
            let image = DefaultImageDecoder
                .decode(
                    &compressed,
                    Some(&ImageFormat::PNG),
                    ImageDecodeLimits::default(),
                )
                .unwrap()
                .unwrap();
            let size = image.size(0);
            let shape = if tag > 4 { (3, 5) } else { (5, 3) };
            assert_eq!((size.width.0, size.height.0), shape, "{name}");
            assert_eq!(image.as_bytes(0).unwrap(), expected, "{name}");
        }
    }
    println!("16 orientation cases passed");
}
