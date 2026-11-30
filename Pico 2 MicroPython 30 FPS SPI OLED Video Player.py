import time
from machine import Pin, SPI
import framebuf

SPI_ID = 0
SCK_PIN = 2   # GP2 -> D0 / SCL
MOSI_PIN = 3  # GP3 -> D1 / SDA
RES_PIN = 4   # GP4 -> RES / RST
DC_PIN = 5    # GP5 -> DC
CS_PIN = 6    # GP6 -> CS

WIDTH = 128
HEIGHT = 64
FRAME_BYTES = WIDTH * HEIGHT // 8  # 1024 bytes
FPS = 30
FRAME_INTERVAL_US = 1_000_000 // FPS

SET_CONTRAST = 0x81
DISPLAY_ALL_ON_RESUME = 0xA4
NORMAL_DISPLAY = 0xA6
DISPLAY_OFF = 0xAE
DISPLAY_ON = 0xAF
SET_MEMORY_ADDR_MODE = 0x20
SET_COLUMN_ADDR = 0x21
SET_PAGE_ADDR = 0x22
SET_START_LINE = 0x40
SET_SEG_REMAP = 0xA0
SET_COM_OUT_DIR = 0xC0
SET_COM_PINS = 0xDA
SET_DISPLAY_OFFSET = 0xD3
SET_DISPLAY_CLOCK_DIV = 0xD5
SET_PRECHARGE = 0xD9
SET_VCOM_DESELECT = 0xDB
CHARGE_PUMP = 0x8D


class SSD1306_SPI:
    def __init__(self, width, height, spi, dc, res, cs):
        self.width = width
        self.height = height
        self.pages = height // 8
        self.spi = spi
        self.dc = dc
        self.res = res
        self.cs = cs

        self.dc.init(Pin.OUT, value=0)
        self.res.init(Pin.OUT, value=1)
        self.cs.init(Pin.OUT, value=1)

        self.buffer = bytearray(self.pages * self.width)
        self.fb = framebuf.FrameBuffer(self.buffer, self.width, self.height, framebuf.MONO_VLSB)
        self.init_display()

    def write_cmd(self, cmd):
        self.cs(1)
        self.dc(0)
        self.cs(0)
        self.spi.write(bytearray([cmd]))
        self.cs(1)

    def write_cmds(self, cmds):
        self.cs(1)
        self.dc(0)
        self.cs(0)
        self.spi.write(bytearray(cmds))
        self.cs(1)

    def init_display(self):
        self.res(1)
        time.sleep_ms(5)
        self.res(0)
        time.sleep_ms(10)
        self.res(1)
        time.sleep_ms(10)

        self.write_cmds([
            DISPLAY_OFF,
            SET_DISPLAY_CLOCK_DIV, 0x80,
            0xA8, self.height - 1,
            SET_DISPLAY_OFFSET, 0x00,
            SET_START_LINE | 0x00,
            CHARGE_PUMP, 0x14,
            SET_MEMORY_ADDR_MODE, 0x00,
            SET_SEG_REMAP | 0x01,
            SET_COM_OUT_DIR | 0x08,
            SET_COM_PINS, 0x12,
            SET_CONTRAST, 0xCF,
            SET_PRECHARGE, 0xF1,
            SET_VCOM_DESELECT, 0x40,
            DISPLAY_ALL_ON_RESUME,
            NORMAL_DISPLAY,
            DISPLAY_ON,
        ])
        self.fb.fill(0)
        self.show()

    def show(self):
        self.write_cmds([
            SET_COLUMN_ADDR, 0, self.width - 1,
            SET_PAGE_ADDR, 0, self.pages - 1,
        ])
        self.cs(1)
        self.dc(1)
        self.cs(0)
        self.spi.write(self.buffer)
        self.cs(1)


def play_video(path="video.bin", loop=True):
    spi = SPI(SPI_ID, baudrate=16_000_000, polarity=0, phase=0,
              sck=Pin(SCK_PIN), mosi=Pin(MOSI_PIN))
    oled = SSD1306_SPI(WIDTH, HEIGHT, spi, Pin(DC_PIN), Pin(RES_PIN), Pin(CS_PIN))

    mv = memoryview(oled.buffer)

    while True:
        try:
            with open(path, "rb") as f:
                while True:
                    t_start = time.ticks_us()
                    bytes_read = f.readinto(mv)
                    if not bytes_read or bytes_read < FRAME_BYTES:
                        break

                    oled.show()

                    elapsed = time.ticks_diff(time.ticks_us(), t_start)
                    remaining = FRAME_INTERVAL_US - elapsed
                    if remaining > 0:
                        time.sleep_us(remaining)
        except OSError:
            print("Could not open:", path)
            time.sleep(1)

        if not loop:
            break


play_video("video.bin", loop=True)