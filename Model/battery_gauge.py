"""MAX17048 LiPo fuel gauge (Adafruit #5580) over I2C.

Wiring: battery -> gauge JST PH -> charger board, and the gauge's STEMMA QT
(3V3, GND, SDA=GPIO 2, SCL=GPIO 3) to the Pi. It shares I2C bus 1 with the
Witty Pi 4. Address 0x36.

Reads the chip's registers directly with smbus2 (or the older python3-smbus),
so it needs no Adafruit Blinka install. On a Mac, or with no gauge connected,
read() just returns None.
"""
import logging
from collections import namedtuple

logger = logging.getLogger(__name__)

try:
    from smbus2 import SMBus
except ImportError:
    try:
        from smbus import SMBus
    except ImportError:
        SMBus = None

I2C_BUS = 1
MAX17048_ADDRESS = 0x36

REG_VCELL = 0x02    # cell voltage, 78.125 uV per bit
REG_SOC = 0x04      # state of charge, 1/256 % per bit
REG_VERSION = 0x08  # chip version, 0x001X on the MAX17048/9
REG_CRATE = 0x16    # charge rate, signed, 0.208 %/hour per bit

BatteryReading = namedtuple("BatteryReading", "percent voltage charge_rate")


def _swap16(word):
    # The MAX17048 sends the high byte first; SMBus word reads assume low byte first.
    return ((word & 0xFF) << 8) | (word >> 8)


class Max17048:
    def __init__(self, bus_number=I2C_BUS, address=MAX17048_ADDRESS):
        self.bus_number = bus_number
        self.address = address
        self._bus = None
        self._missing_logged = False

    def _read_register(self, register):
        return _swap16(self._bus.read_word_data(self.address, register))

    def _connect(self):
        if SMBus is None:
            if not self._missing_logged:
                logger.info("No smbus library available; battery gauge disabled.")
                self._missing_logged = True
            return False
        try:
            self._bus = SMBus(self.bus_number)
            version = self._read_register(REG_VERSION)
            if version & 0xFFF0 != 0x0010:
                raise OSError(f"unexpected chip version 0x{version:04x}")
            logger.info(f"MAX17048 battery gauge found (version 0x{version:04x}).")
            self._missing_logged = False
            return True
        except (OSError, IOError) as e:
            self.close()
            if not self._missing_logged:
                logger.info(f"MAX17048 battery gauge not found on I2C bus {self.bus_number}: {e}")
                self._missing_logged = True
            return False

    def read(self):
        """Returns a BatteryReading, or None when no gauge can be read."""
        if self._bus is None and not self._connect():
            return None
        try:
            voltage = self._read_register(REG_VCELL) * 78.125e-6
            percent = self._read_register(REG_SOC) / 256.0
            crate = self._read_register(REG_CRATE)
            if crate & 0x8000:
                crate -= 0x10000
            return BatteryReading(
                percent=min(percent, 100.0),
                voltage=round(voltage, 3),
                charge_rate=round(crate * 0.208, 1),
            )
        except (OSError, IOError) as e:
            logger.warning(f"Battery gauge read failed: {e}")
            self.close()
            return None

    def close(self):
        if self._bus is not None:
            try:
                self._bus.close()
            except Exception:
                pass
        self._bus = None
