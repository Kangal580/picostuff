# AKTUATOR (gem som main.py på aktuator-Picoen)
# Modtager temperaturbeskeder og tænder alarm (LED + servo) ved overophedning.
from machine import Pin, PWM, UART
import time, hashlib

SIKKER = True                      # Skal stå det samme som på sensoren
NOEGLE = b"580058"
GRAENSE = 27.0                      # Alarmgrænse i grader
TIMEOUT = 5                         # Sekunder uden besked før fejlsikker alarmen går

uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1))
led = Pin("LED", Pin.OUT)
servo = PWM(Pin(15))
servo.freq(50)

def saet_alarm(til):
    led.value(til)
    servo.duty_ns(2000000 if til else 1000000)

def lav_underskrift(tekst):
    k = NOEGLE + bytes(64 - len(NOEGLE))
    indre = hashlib.sha256(bytes(b ^ 0x36 for b in k) + tekst).digest()
    return hashlib.sha256(bytes(b ^ 0x5C for b in k) + indre).digest().hex()

sidste_taeller = 0

def tjek_og_laes_temperatur(linje):
    global sidste_taeller
    dele = linje.split(",")
    if SIKKER:
        taeller, temp, underskrift = dele[0], dele[1], dele[2]
        rigtig_underskrift = lav_underskrift((taeller + "," + temp).encode())
        if underskrift != rigtig_underskrift:
            print("AFVIST: forkert underskrift ->", linje)
            return None
        if int(taeller) <= sidste_taeller:
            print("AFVIST: gammel/genafspillet besked ->", linje)
            return None
        sidste_taeller = int(taeller)
    return float(dele[1])

saet_alarm(False)
sidste_besked_set = time.time()
buffer = b""

while True:
    if uart.any():
        buffer += uart.read()
        # Behandl kun en linje, når vi har set linjeskiftet for enden af den
        while b"\n" in buffer:
            raa_linje, buffer = buffer.split(b"\n", 1)
            try:
                temp = tjek_og_laes_temperatur(raa_linje.decode().strip())
            except (ValueError, IndexError):
                temp = None
            if temp is not None:
                sidste_besked_set = time.time()
                alarm = temp > GRAENSE
                saet_alarm(alarm)
                print("Temp:", temp, "ALARM!" if alarm else "ok")

    if time.time() - sidste_besked_set > TIMEOUT:
        saet_alarm(True)
        print("FEJLSIKKER: ingen gyldig besked i", TIMEOUT, "sek -> ALARM")
        time.sleep(1)
