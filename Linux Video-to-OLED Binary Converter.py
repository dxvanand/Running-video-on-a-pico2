import os
import subprocess
import sys
from PIL import Image

FRAME_SIZE = 128 * 64 // 8  # 1024 bytes per frame for 128x64 SSD1306


def frame_to_ssd1306_pages(img_1bit: Image.Image) -> bytes:
    """Convert a 128x64 1-bit image into SSD1306 vertical page format (1024 bytes)."""
    px = img_1bit.load()
    out = bytearray(FRAME_SIZE)
    for page in range(8):
        row_base = page * 8
        page_offset = page * 128
        for x in range(128):
            byte_val = 0
            for bit in range(8):
                if px[x, row_base + bit]:
                    byte_val |= (1 << bit)
            out[page_offset + x] = byte_val
    return bytes(out)


def convert_video(input_video: str, output_bin: str = "video.bin", fps: int = 30, temp_dir: str = "_oled_frames"):
    os.makedirs(temp_dir, exist_ok=True)
    for f in os.listdir(temp_dir):
        os.remove(os.path.join(temp_dir, f))

    cmd = [
        "ffmpeg", "-y",
        "-i", input_video,
        "-vf", f"fps={fps}",
        os.path.join(temp_dir, "frame_%05d.png")
    ]
    subprocess.run(cmd, check=True)

    frames = sorted(f for f in os.listdir(temp_dir) if f.endswith(".png"))
    if not frames:
        print("No frames extracted.")
        return

    with open(output_bin, "wb") as bin_out:
        for fname in frames:
            path = os.path.join(temp_dir, fname)
            img = Image.open(path).convert("L")

            img.thumbnail((128, 64), Image.Resampling.LANCZOS)
            canvas = Image.new("L", (128, 64), 0)
            paste_x = (128 - img.width) // 2
            paste_y = (64 - img.height) // 2
            canvas.paste(img, (paste_x, paste_y))

            dithered = canvas.convert("1", dither=Image.Dither.FLOYDSTEINBERG)
            bin_out.write(frame_to_ssd1306_pages(dithered))

    print(f"Done! Wrote {len(frames)} frames ({os.path.getsize(output_bin)} bytes) to {output_bin}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 video_to_oled_bin.py input_video.mp4 [output.bin] [fps]")
        sys.exit(1)
    vid = sys.argv[1]
    out_file = sys.argv[2] if len(sys.argv) > 2 else "video.bin"
    target_fps = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    convert_video(vid, out_file, target_fps)