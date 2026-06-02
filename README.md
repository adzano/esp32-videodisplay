# ESP32 Video Display

Play videos on a 128x64 SSD1306 OLED display using an ESP32. Videos are converted to 1-bit monochrome raw binary and stored in SPIFFS, then played back at 30 FPS.

## Wiring (I2C)

| OLED Pin | ESP32 Pin |
|----------|-----------|
| VCC      | 3.3V      |
| GND      | GND       |
| SDA      | GPIO 21   |
| SCL      | GPIO 22   |

## How to Use

### Requirements

- [PlatformIO](https://platformio.org/) (IDE or CLI)
- Python 3 with Pillow (`pip install Pillow`)
- [FFmpeg](https://ffmpeg.org/download.html)

### Convert a Video

1. Edit `convert_video.py` and set `INPUT_VIDEO` to your MP4 file path
2. Run: `python convert_video.py`
3. This generates `data/video.bin` (128x64, 1-bit, 30 FPS)

### Upload to ESP32

1. Build and upload the firmware: `pio run --target upload`
2. Upload the filesystem image: `pio run --target uploadfs`

### Limitations

- SPIFFS is limited to ~1.5 MB, so videos longer than ~50 seconds (at 30 FPS) will be truncated
- Display is monochrome 1-bit — works best with high-contrast source videos

## Credits

This project is based on [ESP32_Video_Display](https://github.com/younes-makhchan/ESP32_Video_Display) by Younes Makhchan, which is also based on [ESP32_BadApple](https://github.com/hackffm/ESP32_BadApple) by hackffm.
