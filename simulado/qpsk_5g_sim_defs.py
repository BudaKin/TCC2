"""
Constantes e funções auxiliares do flowgraph (as mesmas do qpsk_5g_hw.py).

As variáveis do flowgraph usam:
  defs.calcular_K(R, N, bits_numero): K = round(R*N), conferindo N e K;
  defs.bits_do_hex(hex): access code em hexadecimal -> string de bits (MSB primeiro);
  defs.descrever_codigo(...): texto do rótulo 'Código' da janela.
"""

CRC_BITS = 32    # CRC-32 anexado a cada quadro (faz parte dos K bits de informação)
N_MAX = 1024     # tamanho da sequência de confiabilidade RelSeq (5G NR)


def fracao(texto):
    """Aceita '0.5', '1/2' ou um número."""
    if isinstance(texto, (int, float)):
        return float(texto)
    try:
        if '/' in texto:
            num, den = texto.split('/')
            return float(num) / float(den)
        return float(texto)
    except (ValueError, ZeroDivisionError):
        raise ValueError(f'taxa inválida: {texto!r} (use 0.5 ou 1/2)')


def validar_codigo(N, K, bits_numero=32):
    """Confere se (N, K) funciona neste fluxo; levanta ValueError se não."""
    N, K = int(N), int(K)
    if N <= 0 or N > N_MAX or N & (N - 1):
        raise ValueError(f'N = {N} inválido: use potência de 2 até {N_MAX}')
    k_min = CRC_BITS + bits_numero    # CRC-32 + número do quadro precisam caber
    if not k_min <= K < N:
        raise ValueError(f'K = {K} inválido para N = {N}: use {k_min} <= K <= {N - 1} '
                         f'(R entre {k_min / N:.3f} e {(N - 1) / N:.3f})')


def calcular_K(R, N, bits_numero=32):
    """K = round(R*N) para a taxa R ('1/2', '0.1', ...), conferido com validar_codigo."""
    K = round(fracao(R) * int(N))
    validar_codigo(N, K, bits_numero)
    return K


def descrever_codigo(N, K, bits_dados, bit_rate, sync_len):
    """Texto do rótulo 'Código' da janela."""
    vazao = bit_rate * bits_dados / (N + sync_len)
    return (f'N = {N}, K = {K}, R = {K / N:.3f}, {bits_dados} bits úteis por quadro, '
            f'vazão teórica {vazao:,.0f} bit/s')


def bits_do_hex(hexa):
    """Access code em hexadecimal -> string de 0s e 1s (MSB primeiro)."""
    bits = ''.join(f'{b:08b}' for b in bytes.fromhex(hexa))
    if not bits:
        raise ValueError('access code vazio')
    return bits
