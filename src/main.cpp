/*
 * ESP32 Video Player for SSD1306 OLED Display
 * Plays 128x64 1-bit video at 30 FPS from SPIFFS
 * Based on: https://github.com/younes-makhchan/ESP32_Video_Display
 *
 * Wiring (I2C):
 *   OLED VCC  -> ESP32 3.3V
 *   OLED GND  -> ESP32 GND
 *   OLED SDA  -> ESP32 GPIO 21
 *   OLED SCL  -> ESP32 GPIO 22
 */

#include <Arduino.h>
#include "FS.h"
#include "SPIFFS.h"
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

// Display setup
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define I2C_SDA 21
#define I2C_SCL 22
#define OLED_ADDRESS 0x3C

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// Frame timing
#define TARGET_FPS 30
#define FRAME_DELAY_MS (1000 / TARGET_FPS)  // ~33ms per frame

// Video parameters
#define FRAME_WIDTH 128
#define FRAME_HEIGHT 64
#define BYTES_PER_FRAME (FRAME_WIDTH * FRAME_HEIGHT / 8)  // 1024 bytes

// File handle
File videoFile;
uint32_t totalFrames = 0;
uint32_t currentFrame = 0;

void displayFrame(uint8_t* frameData) {
    display.clearDisplay();
    
    for (uint16_t i = 0; i < BYTES_PER_FRAME; i++) {
        uint8_t byte = frameData[i];
        uint16_t x = (i % (FRAME_WIDTH / 8)) * 8;
        uint16_t y = i / (FRAME_WIDTH / 8);
        
        for (int bit = 7; bit >= 0; bit--) {
            if (byte & (1 << bit)) {
                display.drawPixel(x + (7 - bit), y, SSD1306_WHITE);
            }
        }
    }
    
    display.display();
}

void setup() {
    Serial.begin(115200);
    delay(100);
    
    Serial.println("\n=== Love Me Not - Video Player ===");
    
    Wire.begin(I2C_SDA, I2C_SCL);
    
    Serial.println("Initializing display...");
    if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS)) {
        Serial.println("SSD1306 allocation failed");
        while(1);
    }
    
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.println("Initializing...");
    display.display();
    
    // Initialize SPIFFS
    Serial.println("Mounting SPIFFS...");
    if (!SPIFFS.begin(true)) {
        Serial.println("SPIFFS mount failed");
        display.clearDisplay();
        display.setCursor(0, 0);
        display.println("SPIFFS mount failed!");
        display.display();
        while(1);
    }
    
    // Open video file
    Serial.println("Opening video file...");
    videoFile = SPIFFS.open("/video.bin", "r");
    if (!videoFile) {
        Serial.println("Failed to open /video.bin");
        display.clearDisplay();
        display.setCursor(0, 0);
        display.println("video.bin not found!");
        display.println("Upload data folder");
        display.println("to SPIFFS first!");
        display.display();
        while(1);
    }
    
    // Calculate total frames
    uint32_t fileSize = videoFile.size();
    totalFrames = fileSize / BYTES_PER_FRAME;
    
    Serial.print("File size: ");
    Serial.print(fileSize);
    Serial.println(" bytes");
    Serial.print("Total frames: ");
    Serial.println(totalFrames);
    Serial.print("Duration: ");
    Serial.print(totalFrames / (float)TARGET_FPS);
    Serial.println(" seconds");
    
    display.clearDisplay();
    display.setCursor(0, 0);
    display.print("Ready! ");
    display.print(totalFrames);
    display.println(" frames");
    display.display();
    delay(1000);
    
    Serial.println("Starting playback...");
}

void loop() {
    static uint32_t lastFrameTime = 0;
    uint32_t currentTime = millis();
    
    if (currentTime - lastFrameTime < FRAME_DELAY_MS) {
        return;
    }
    
    lastFrameTime = currentTime;
    
    static uint8_t frameBuffer[BYTES_PER_FRAME];
    
    if (videoFile.available() >= BYTES_PER_FRAME) {
        int bytesRead = videoFile.read(frameBuffer, BYTES_PER_FRAME);
        
        if (bytesRead == BYTES_PER_FRAME) {
            displayFrame(frameBuffer);
            currentFrame++;
            
            if (currentFrame % 30 == 0) {
                Serial.print("Frame ");
                Serial.print(currentFrame);
                Serial.print("/");
                Serial.print(totalFrames);
                Serial.print(" (");
                Serial.print((currentFrame * 100) / totalFrames);
                Serial.println("%)");
            }
        }
    } else {
        // End of video - loop
        Serial.println("Looping...");
        videoFile.seek(0);
        currentFrame = 0;
    }
}
