"""
Convert MP4 video to raw binary format for ESP32 SSD1306 OLED display.
Output: 128x64, 1-bit monochrome, raw binary frames.

Usage:
    python convert_video.py

Requirements:
    pip install Pillow
    FFmpeg must be installed and in PATH
"""

import subprocess
import os
import struct
from PIL import Image
import tempfile
import shutil

# Configuration
INPUT_VIDEO = r"C:\Users\Adzano\Documents\Personal Projects\iot\lovemenot\video\lovemenot.mp4"
OUTPUT_FILE = r"C:\Users\Adzano\Documents\Personal Projects\iot\lovemenot\data\video.bin"
FRAME_WIDTH = 128
FRAME_HEIGHT = 64
TARGET_FPS = 30
DITHER = True  # Floyd-Steinberg dithering for better quality

def extract_frames(video_path, output_dir, fps):
    """Use FFmpeg to extract frames as grayscale PNGs."""
    print(f"Extracting frames at {fps} FPS...")
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vf", f"fps={fps},scale={FRAME_WIDTH}:{FRAME_HEIGHT}:flags=lanczos,format=gray",
        "-y",
        os.path.join(output_dir, "frame_%06d.png")
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("FFmpeg error:")
        print(result.stderr)
        return False
    return True

def convert_frame_to_binary(image_path):
    """Convert a grayscale PNG frame to 1-bit binary data (1024 bytes)."""
    img = Image.open(image_path).convert('L')  # Ensure grayscale
    
    if DITHER:
        # Floyd-Steinberg dithering for better visual quality
        img = img.convert('1')  # PIL uses dithering by default
    else:
        # Simple threshold
        img = img.point(lambda x: 255 if x > 128 else 0, '1')
    
    # Convert to raw bytes (MSB first, matching the ESP32 code)
    frame_bytes = bytearray(FRAME_WIDTH * FRAME_HEIGHT // 8)
    
    pixels = img.load()
    for y in range(FRAME_HEIGHT):
        for x in range(FRAME_WIDTH):
            byte_index = y * (FRAME_WIDTH // 8) + x // 8
            bit_index = 7 - (x % 8)
            # In PIL '1' mode: 255 = white, 0 = black
            if pixels[x, y]:
                frame_bytes[byte_index] |= (1 << bit_index)
    
    return bytes(frame_bytes)

def main():
    print("=== ESP32 Video Converter ===")
    print(f"Input:  {INPUT_VIDEO}")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Format: {FRAME_WIDTH}x{FRAME_HEIGHT}, 1-bit, {TARGET_FPS} FPS")
    print()
    
    if not os.path.exists(INPUT_VIDEO):
        print(f"ERROR: Input video not found: {INPUT_VIDEO}")
        return
    
    # Check FFmpeg
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except FileNotFoundError:
        print("ERROR: FFmpeg not found. Install it and add to PATH.")
        print("Download: https://ffmpeg.org/download.html")
        return
    
    # Create temp directory for frames
    temp_dir = tempfile.mkdtemp(prefix="esp32_video_")
    print(f"Temp directory: {temp_dir}")
    
    try:
        # Extract frames
        if not extract_frames(INPUT_VIDEO, temp_dir, TARGET_FPS):
            print("Failed to extract frames.")
            return
        
        # Get list of frame files
        frame_files = sorted([
            f for f in os.listdir(temp_dir) if f.startswith("frame_") and f.endswith(".png")
        ])
        
        total_frames = len(frame_files)
        print(f"\nExtracted {total_frames} frames")
        
        if total_frames == 0:
            print("ERROR: No frames extracted!")
            return
        
        # Check SPIFFS size limit (~1.5MB typical)
        estimated_size = total_frames * (FRAME_WIDTH * FRAME_HEIGHT // 8)
        print(f"Estimated output size: {estimated_size / 1024:.1f} KB ({estimated_size / 1024 / 1024:.2f} MB)")
        
        if estimated_size > 1.5 * 1024 * 1024:
            print(f"\nWARNING: Output exceeds typical SPIFFS size (1.5 MB)!")
            max_frames = int(1.5 * 1024 * 1024 / (FRAME_WIDTH * FRAME_HEIGHT // 8))
            duration = max_frames / TARGET_FPS
            print(f"  Max frames for 1.5MB: {max_frames} (~{duration:.1f} seconds)")
            print(f"  Truncating to {max_frames} frames...")
            frame_files = frame_files[:max_frames]
            total_frames = len(frame_files)
        
        # Convert frames to binary
        print(f"\nConverting {total_frames} frames to binary...")
        
        os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
        
        with open(OUTPUT_FILE, 'wb') as out:
            for i, frame_file in enumerate(frame_files):
                frame_path = os.path.join(temp_dir, frame_file)
                frame_data = convert_frame_to_binary(frame_path)
                out.write(frame_data)
                
                if (i + 1) % 50 == 0 or (i + 1) == total_frames:
                    print(f"  Processed {i + 1}/{total_frames} frames ({(i+1)*100//total_frames}%)")
        
        final_size = os.path.getsize(OUTPUT_FILE)
        duration = total_frames / TARGET_FPS
        
        print(f"\n=== Done! ===")
        print(f"Output: {OUTPUT_FILE}")
        print(f"Size: {final_size / 1024:.1f} KB")
        print(f"Frames: {total_frames}")
        print(f"Duration: {duration:.1f} seconds")
        print(f"\nNext step: Upload SPIFFS filesystem to ESP32:")
        print(f"  PlatformIO: 'Upload Filesystem Image' task")
        
    finally:
        # Cleanup temp files
        shutil.rmtree(temp_dir, ignore_errors=True)
        print("\nTemp files cleaned up.")

if __name__ == "__main__":
    main()
