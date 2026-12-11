"""
Medidor de BLER por numeracao de quadros.

O TX escreve um numero sequencial (0, 1, 2, ...) nos primeiros 'bits_numero'
bits de dados de cada quadro (bloco 'Numerador de quadros', no TX).
Este medidor fica na saida do CRC, que so deixa passar quadros corretos, e le
esse numero. Se chegam os quadros 7 e 10, os quadros 8 e 9 se perderam: 2 erros.

Um quadro so entra na conta (como certo ou como perdido) depois de ter saido
do receptor; por isso o numero de erros nunca diminui. Quadros que o receptor
nem chegou a detectar tambem contam como erro.

Qualquer mensagem na porta 'zerar' recomeca a contagem.
"""
import threading
import time

import numpy as np
import pmt
from gnuradio import gr


class blk(gr.sync_block):
    """
    Medidor de BLER por numeracao de quadros.

    Fica na saida do CRC (so passam quadros certos) e le o numero que o TX
    escreveu em cada quadro: os numeros que faltam sao quadros perdidos.
    A funcao resumo() devolve o texto mostrado no rotulo BLER.
    Qualquer mensagem na porta 'zerar' recomeca a contagem.
    """

    def __init__(self, bits_por_quadro=480, bits_numero=32):
        gr.sync_block.__init__(
            self,
            name='Medidor de BLER',
            in_sig=[np.uint8],
            out_sig=None,
        )
        self.bits_por_quadro = int(bits_por_quadro)
        self.bits_numero = int(bits_numero)
        self._modulo = 1 << self.bits_numero
        self._salto_max = self._modulo >> 8      # com 32 bits: 2**24 quadros (~6 h no ar)
        self._pesos = 1 << np.arange(self.bits_numero - 1, -1, -1, dtype=np.int64)
        self._sobra = np.zeros(0, dtype=np.uint8)   # pedaco de quadro que chegou incompleto
        self._trava = threading.Lock()              # resumo() e chamado de outra thread
        self._zerar(None)
        self.message_port_register_in(pmt.intern('zerar'))
        self.set_msg_handler(pmt.intern('zerar'), self._zerar)

    def _zerar(self, msg):
        with self._trava:
            self.ultimo = None       # numero do ultimo quadro correto
            self.n_ok = 0            # quadros corretos
            self.n_total = 0         # quadros corretos + perdidos
            self.t_ultimo = None     # instante em que chegou o ultimo quadro correto
            self.incoerentes = 0     # saltos absurdos na numeracao

    def _registrar(self, numero):
        if self.ultimo is not None:
            salto = (numero - self.ultimo) % self._modulo
            if salto == 0:
                return                       # quadro repetido: ignora
            if salto <= self._salto_max:
                self.n_total += salto        # (salto - 1) quadros perdidos + este
                self.n_ok += 1
                self.ultimo = numero
                return
            # Salto absurdo (a numeracao voltou: o TX foi reiniciado).
            # Os quadros do intervalo sao desconhecidos; recomeca deste.
            self.incoerentes += 1
        self.ultimo = numero
        self.n_total += 1
        self.n_ok += 1

    def work(self, input_items, output_items):
        L = self.bits_por_quadro
        bits = np.concatenate((self._sobra, input_items[0]))
        n = bits.size // L
        self._sobra = bits[n * L:].copy()
        if n:
            cabecalhos = bits[:n * L].reshape(n, L)[:, :self.bits_numero]
            numeros = cabecalhos.astype(np.int64) @ self._pesos
            with self._trava:
                for numero in numeros.tolist():
                    self._registrar(numero)
                self.t_ultimo = time.monotonic()
        return len(input_items[0])

    def resumo(self):
        with self._trava:
            total, ok = self.n_total, self.n_ok
            t, incoerentes = self.t_ultimo, self.incoerentes
        if total == 0:
            return 'aguardando quadros...'
        if 2 * incoerentes > ok:
            return 'numeracao nao confere: atualize o TX e clique em Zerar BLER'
        erros = total - ok
        texto = f'{erros / total:.2e}   ({erros} erros em {total} quadros)'
        parado = time.monotonic() - t
        if parado > 1.0:
            texto += f'   [nenhum quadro correto ha {parado:.0f} s]'
        return texto
