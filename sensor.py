# SENSOR (gem som main.py på sensor-Picoen)
# Måler temperatur med AHT2x og sender den over UART hvert sekund.
from machine import Pin, I2C, UART
import time, hashlib

SIKKER = True                      # Sæt til True i opgavens 3. del
NOEGLE = b"580058"     # Skal være ens på sensor og aktuator

i2c = I2C(0, sda=Pin(4), scl=Pin(5))
uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1))
i2c.writeto(0x38, b"\xbe\x08\x00")  # start AHT2x
time.sleep(0.1)

def laes_temperatur():
    i2c.writeto(0x38, b"\xac\x33\x00")
    time.sleep(0.1)
    data = i2c.readfrom(0x38, 6)
    raa = ((data[3] & 0x0F) << 16) | (data[4] << 8) | data[5]
    return raa * 200 / 1048576 - 50

def lav_underskrift(tekst):
    # En simpel underskrift: sha256 af (nøgle + besked). Kun aktuatoren,
    # der kender NOEGLE, kan regne den samme underskrift ud.
    return hashlib.sha256(NOEGLE + tekst).digest().hex()

taeller = 0
while True:
    temperatur = laes_temperatur()
    taeller += 1
    besked = "{},{:.2f}".format(taeller, temperatur)
    if SIKKER:
        besked += "," + lav_underskrift(besked.encode())
    uart.write(besked + "\n")
    print("Sendt:", besked)
    time.sleep(1)