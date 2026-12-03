"""Voz pré-renderizada com espeak-ng (pt-BR), local e gratuita, para a prova de conceito.

Uso: python3 voz_espeak.py "<texto>" saida.wav [velocidade] [tom]
Usa a biblioteca que vem no pacote pip espeakng-loader (sem serviço online).
"""
import ctypes
import sys
import wave

import espeakng_loader as el

texto, saida = sys.argv[1], sys.argv[2]
velocidade = int(sys.argv[3]) if len(sys.argv) > 3 else 165
tom = int(sys.argv[4]) if len(sys.argv) > 4 else 45
lib = ctypes.cdll.LoadLibrary(el.get_library_path())
taxa = lib.espeak_Initialize(2, 0, el.get_data_path().encode(), 0)  # 2 = síncrono, sem tocar
amostras = bytearray()
CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)


@CB
def receber(buf, n, eventos):
    if n > 0:
        amostras.extend(ctypes.string_at(buf, n * 2))
    return 0


lib.espeak_SetSynthCallback(receber)
lib.espeak_SetVoiceByName(b"pt-br")
lib.espeak_SetParameter(1, velocidade, 0)  # espeakRATE
lib.espeak_SetParameter(3, tom, 0)  # espeakPITCH
lib.espeak_SetParameter(4, 70, 0)  # espeakRANGE (entonação mais viva)
t = texto.encode("utf-8")
lib.espeak_Synth(t, len(t) + 1, 0, 0, 0, 0x01, None, None)  # 0x01 = espeakCHARS_UTF8
lib.espeak_Synchronize()
with wave.open(saida, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(taxa)
    w.writeframes(bytes(amostras))
print("ok", saida, taxa, len(amostras) // 2)
