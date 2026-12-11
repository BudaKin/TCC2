"""
Contador (TX): número do quadro.
"""
import numpy as np
from gnuradio import gr


class blk(gr.sync_block):
    """
    Contador: 0, 1, 2, ... com 'bits' bits cada, o mais significativo primeiro.

    Fica na entrada 0 do Stream Mux que monta os dados de cada quadro: o número
    vai na frente dos dados, sem sobrescrever nada. O Medidor de BLER do RX usa
    esse número para saber quais quadros se perderam.
    """

    def __init__(self, bits=32):
        gr.sync_block.__init__(self, name='Contador', in_sig=None, out_sig=[np.uint8])
        self.bits = bits
        self.numero = 0                       # próximo número a sair
        self.set_output_multiple(bits)        # sempre há espaço para um número inteiro

    def work(self, input_items, output_items):
        out = output_items[0]
        binario = format(self.numero % 2**self.bits, f'0{self.bits}b')   # ex.: 5 -> '000...101'
        out[:self.bits] = [int(b) for b in binario]
        self.numero += 1
        return self.bits                      # um número (32 bits) por chamada
