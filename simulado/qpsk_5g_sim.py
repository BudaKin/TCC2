#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: QPSK - 5G (TX HackRF + RX RTL-SDR), número do quadro inserido (Contador)
# Description: Enlace QPSK com código polar (5G NR) e medidor de BLER por numeração de quadros. Convertido do qpsk_5g_hw.py. O número do quadro sai do bloco Contador e é inserido na frente dos dados (não sobrescreve nada).
# GNU Radio version: 3.10.12.0

from PyQt5 import Qt
from gnuradio import qtgui
from PyQt5 import QtCore
from gnuradio import analog
from gnuradio import blocks
from gnuradio import channels
from gnuradio.filter import firdes
from gnuradio import digital
from gnuradio import filter
from gnuradio import eng_notation
from gnuradio import fec
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
from PyQt5 import Qt
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
import numpy as np
import qpsk_5g_sim_defs as defs  # embedded python module
import qpsk_5g_sim_epy_block_0_0 as epy_block_0_0  # embedded python block
import qpsk_5g_sim_epy_block_1 as epy_block_1  # embedded python block
import qpsk_5g_sim_epy_block_2 as epy_block_2  # embedded python block
import threading
import time



class qpsk_5g_sim(gr.top_block, Qt.QWidget):

    def __init__(self, N=1024, R='1/2', rx_args='rtl=0', tx_args='hackrf=0'):
        gr.top_block.__init__(self, "QPSK - 5G (TX HackRF + RX RTL-SDR), número do quadro inserido (Contador)", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("QPSK - 5G (TX HackRF + RX RTL-SDR), número do quadro inserido (Contador)")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme('gnuradio-grc'))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("gnuradio/flowgraphs", "qpsk_5g_sim")

        try:
            geometry = self.settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)
        self.flowgraph_started = threading.Event()

        ##################################################
        # Parameters
        ##################################################
        self.N = N
        self.R = R
        self.rx_args = rx_args
        self.tx_args = tx_args

        ##################################################
        # Variables
        ##################################################
        self.bit_rate = bit_rate = 800e3
        self.tx_sps = tx_sps = 24
        self.rx_sps = rx_sps = 6
        self.bits_numero = bits_numero = 32
        self.baud_rate = baud_rate = bit_rate / 2
        self.access_code_hex = access_code_hex = '8886F500DD8000B32D37E0DE9F387398A1D15D68'
        self.tx_samp_rate = tx_samp_rate = baud_rate * tx_sps
        self.rx_samp_rate = rx_samp_rate = baud_rate * rx_sps
        self.access_code = access_code = defs.bits_do_hex(access_code_hex)
        self.RelSeq = RelSeq = np.array([0, 1, 2, 4, 8, 16, 32, 3, 5, 64, 9, 6, 17, 10, 18, 128, 12, 33, 65, 20, 256, 34, 24, 36, 7, 129, 66, 512, 11, 40, 68, 130, 19, 13, 48, 14, 72, 257, 21, 132, 35, 258, 26, 513, 80, 37, 25, 22, 136, 260, 264, 38, 514, 96, 67, 41, 144, 28, 69, 42, 516, 49, 74, 272, 160, 520, 288, 528, 192, 544, 70, 44, 131, 81, 50, 73, 15, 320, 133, 52, 23, 134, 384, 76, 137, 82, 56, 27, 97, 39, 259, 84, 138, 145, 261, 29, 43, 98, 515, 88, 140, 30, 146, 71, 262, 265, 161, 576, 45, 100, 640, 51, 148, 46, 75, 266, 273, 517, 104, 162, 53, 193, 152, 77, 164, 768, 268, 274, 518, 54, 83, 57, 521, 112, 135, 78, 289, 194, 85, 276, 522, 58, 168, 139, 99, 86, 60, 280, 89, 290, 529, 524, 196, 141, 101, 147, 176, 142, 530, 321, 31, 200, 90, 545, 292, 322, 532, 263, 149, 102, 105, 304, 296, 163, 92, 47, 267, 385, 546, 324, 208, 386, 150, 153, 165, 106, 55, 328, 536, 577, 548, 113, 154, 79, 269, 108, 578, 224, 166, 519, 552, 195, 270, 641, 523, 275, 580, 291, 59, 169, 560, 114, 277, 156, 87, 197, 116, 170, 61, 531, 525, 642, 281, 278, 526, 177, 293, 388, 91, 584, 769, 198, 172, 120, 201, 336, 62, 282, 143, 103, 178, 294, 93, 644, 202, 592, 323, 392, 297, 770, 107, 180, 151, 209, 284, 648, 94, 204, 298, 400, 608, 352, 325, 533, 155, 210, 305, 547, 300, 109, 184, 534, 537, 115, 167, 225, 326, 306, 772, 157, 656, 329, 110, 117, 212, 171, 776, 330, 226, 549, 538, 387, 308, 216, 416, 271, 279, 158, 337, 550, 672, 118, 332, 579, 540, 389, 173, 121, 553, 199, 784, 179, 228, 338, 312, 704, 390, 174, 554, 581, 393, 283, 122, 448, 353, 561, 203, 63, 340, 394, 527, 582, 556, 181, 295, 285, 232, 124, 205, 182, 643, 562, 286, 585, 299, 354, 211, 401, 185, 396, 344, 586, 645, 593, 535, 240, 206, 95, 327, 564, 800, 402, 356, 307, 301, 417, 213, 568, 832, 588, 186, 646, 404, 227, 896, 594, 418, 302, 649, 771, 360, 539, 111, 331, 214, 309, 188, 449, 217, 408, 609, 596, 551, 650, 229, 159, 420, 310, 541, 773, 610, 657, 333, 119, 600, 339, 218, 368, 652, 230, 391, 313, 450, 542, 334, 233, 555, 774, 175, 123, 658, 612, 341, 777, 220, 314, 424, 395, 673, 583, 355, 287, 183, 234, 125, 557, 660, 616, 342, 316, 241, 778, 563, 345, 452, 397, 403, 207, 674, 558, 785, 432, 357, 187, 236, 664, 624, 587, 780, 705, 126, 242, 565, 398, 346, 456, 358, 405, 303, 569, 244, 595, 189, 566, 676, 361, 706, 589, 215, 786, 647, 348, 419, 406, 464, 680, 801, 362, 590, 409, 570, 788, 597, 572, 219, 311, 708, 598, 601, 651, 421, 792, 802, 611, 602, 410, 231, 688, 653, 248, 369, 190, 364, 654, 659, 335, 480, 315, 221, 370, 613, 422, 425, 451, 614, 543, 235, 412, 343, 372, 775, 317, 222, 426, 453, 237, 559, 833, 804, 712, 834, 661, 808, 779, 617, 604, 433, 720, 816, 836, 347, 897, 243, 662, 454, 318, 675, 618, 898, 781, 376, 428, 665, 736, 567, 840, 625, 238, 359, 457, 399, 787, 591, 678, 434, 677, 349, 245, 458, 666, 620, 363, 127, 191, 782, 407, 436, 626, 571, 465, 681, 246, 707, 350, 599, 668, 790, 460, 249, 682, 573, 411, 803, 789, 709, 365, 440, 628, 689, 374, 423, 466, 793, 250, 371, 481, 574, 413, 603, 366, 468, 655, 900, 805, 615, 684, 710, 429, 794, 252, 373, 605, 848, 690, 713, 632, 482, 806, 427, 904, 414, 223, 663, 692, 835, 619, 472, 455, 796, 809, 714, 721, 837, 716, 864, 810, 606, 912, 722, 696, 377, 435, 817, 319, 621, 812, 484, 430, 838, 667, 488, 239, 378, 459, 622, 627, 437, 380, 818, 461, 496, 669, 679, 724, 841, 629, 351, 467, 438, 737, 251, 462, 442, 441, 469, 247, 683, 842, 738, 899, 670, 783, 849, 820, 728, 928, 791, 367, 901, 630, 685, 844, 633, 711, 253, 691, 824, 902, 686, 740, 850, 375, 444, 470, 483, 415, 485, 905, 795, 473, 634, 744, 852, 960, 865, 693, 797, 906, 715, 807, 474, 636, 694, 254, 717, 575, 913, 798, 811, 379, 697, 431, 607, 489, 866, 723, 486, 908, 718, 813, 476, 856, 839, 725, 698, 914, 752, 868, 819, 814, 439, 929, 490, 623, 671, 739, 916, 463, 843, 381, 497, 930, 821, 726, 961, 872, 492, 631, 729, 700, 443, 741, 845, 920, 382, 822, 851, 730, 498, 880, 742, 445, 471, 635, 932, 687, 903, 825, 500, 846, 745, 826, 732, 446, 962, 936, 475, 853, 867, 637, 907, 487, 695, 746, 828, 753, 854, 857, 504, 799, 255, 964, 909, 719, 477, 915, 638, 748, 944, 869, 491, 699, 754, 858, 478, 968, 383, 910, 815, 976, 870, 917, 727, 493, 873, 701, 931, 756, 860, 499, 731, 823, 922, 874, 918, 502, 933, 743, 760, 881, 494, 702, 921, 501, 876, 847, 992, 447, 733, 827, 934, 882, 937, 963, 747, 505, 855, 924, 734, 829, 965, 938, 884, 506, 749, 945, 966, 755, 859, 940, 830, 911, 871, 639, 888, 479, 946, 750, 969, 508, 861, 757, 970, 919, 875, 862, 758, 948, 977, 923, 972, 761, 877, 952, 495, 703, 935, 978, 883, 762, 503, 925, 878, 735, 993, 885, 939, 994, 980, 926, 764, 941, 967, 886, 831, 947, 507, 889, 984, 751, 942, 996, 971, 890, 509, 949, 973, 1000, 892, 950, 863, 759, 1008, 510, 979, 953, 763, 974, 954, 879, 981, 982, 927, 995, 765, 956, 887, 985, 997, 986, 943, 891, 998, 766, 511, 988, 1001, 951, 1002, 893, 975, 894, 1009, 955, 1004, 1010, 957, 983, 958, 987, 1012, 999, 1016, 767, 989, 1003, 990, 1005, 959, 1011, 1013, 895, 1006, 1014, 1017, 1018, 991, 1020, 1007, 1015, 1019, 1021, 1022, 1023])
        self.K = K = defs.calcular_K(R, N, bits_numero)
        self.vazao_probe = vazao_probe = 0
        self.tx_rrc_taps = tx_rrc_taps = firdes.root_raised_cosine(tx_sps, tx_samp_rate,baud_rate, 0.25, (11*tx_sps))
        self.sync_len = sync_len = len(access_code)
        self.samp_rate_probe = samp_rate_probe = 0
        self.rx_rrc_taps = rx_rrc_taps = firdes.root_raised_cosine(rx_sps, rx_samp_rate,baud_rate, 0.25, (11*rx_sps))
        self.frozen_val = frozen_val = np.zeros(N-K, dtype=int)
        self.frozen_pos = frozen_pos = np.sort(RelSeq[RelSeq < N][:N-K])
        self.bler_probe = bler_probe = 'aguardando quadros...'
        self.bits_dados = bits_dados = K - defs.CRC_BITS
        self.baud_rate_probe = baud_rate_probe = 0
        self.tx_taps = tx_taps = np.array(tx_rrc_taps)
        self.rx_taps = rx_taps = np.array(rx_rrc_taps)
        self.rotulo_vazao = rotulo_vazao = vazao_probe
        self.rotulo_bler = rotulo_bler = bler_probe
        self.rotulo_baud = rotulo_baud = baud_rate_probe
        self.rotulo_amostras = rotulo_amostras = samp_rate_probe
        self.rftxgain = rftxgain = 0
        self.rfrxgain = rfrxgain = 3.7
        self.qpsk = qpsk = digital.constellation_qpsk().base()
        self.qpsk.set_npwr(1.0)
        self.noise_v = noise_v = 50
        self.limiar_ac = limiar_ac = 0.6
        self.info_codigo = info_codigo = defs.descrever_codigo(N, K, bits_dados, bit_rate, sync_len)
        self.iftxgain = iftxgain = 40
        self.freq = freq = 670000000
        self.PC_enc = PC_enc = fec.polar_encoder.make(N,K, frozen_pos, frozen_val, False)
        self.PC_dec = PC_dec = fec.polar_decoder_sc.make(N,K, frozen_pos, frozen_val)

        ##################################################
        # Blocks
        ##################################################

        self._rftxgain_range = qtgui.Range(0, 14, 14, 0, 200)
        self._rftxgain_win = qtgui.RangeWidget(self._rftxgain_range, self.set_rftxgain, "Ganho RF do TX (amplificador do HackRF: 0 ou 14 dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._rftxgain_win, 1, 0, 1, 2)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._rfrxgain_range = qtgui.Range(0, 49.6, 1, 3.7, 200)
        self._rfrxgain_win = qtgui.RangeWidget(self._rfrxgain_range, self.set_rfrxgain, "Ganho RF do RX (dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._rfrxgain_win, 3, 0, 1, 2)
        for r in range(3, 4):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._iftxgain_range = qtgui.Range(0, 47, 1, 40, 200)
        self._iftxgain_win = qtgui.RangeWidget(self._iftxgain_range, self.set_iftxgain, "Ganho IF do TX (dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._iftxgain_win, 2, 0, 1, 2)
        for r in range(2, 3):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.epy_block_1 = epy_block_1.blk(bits_por_quadro=bits_dados, bits_numero=bits_numero)
        self.blocks_probe_rate_0_1 = blocks.probe_rate(gr.sizeof_char*1, 500.0, 0.15, "vazão")
        self.blocks_probe_rate_0_0 = blocks.probe_rate(gr.sizeof_gr_complex*1, 500.0, 0.15, "samp rate (rtl)")
        self.blocks_probe_rate_0 = blocks.probe_rate(gr.sizeof_gr_complex*1, 500.0, 0.15, "baud rate")
        self.zerar_bler = _zerar_bler_toggle_button = qtgui.MsgPushButton('Zerar BLER', 'pressed',1,"default","default")
        self.zerar_bler = _zerar_bler_toggle_button

        self.top_grid_layout.addWidget(_zerar_bler_toggle_button, 5, 1, 1, 1)
        for r in range(5, 6):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        def _vazao_probe_probe():
          self.flowgraph_started.wait()
          while True:

            val = self.blocks_probe_rate_0_1.rate()
            try:
              try:
                self.doc.add_next_tick_callback(functools.partial(self.set_vazao_probe,val))
              except AttributeError:
                self.set_vazao_probe(val)
            except AttributeError:
              pass
            time.sleep(1.0 / (2))
        _vazao_probe_thread = threading.Thread(target=_vazao_probe_probe)
        _vazao_probe_thread.daemon = True
        _vazao_probe_thread.start()
        def _samp_rate_probe_probe():
          self.flowgraph_started.wait()
          while True:

            val = self.blocks_probe_rate_0_0.rate()
            try:
              try:
                self.doc.add_next_tick_callback(functools.partial(self.set_samp_rate_probe,val))
              except AttributeError:
                self.set_samp_rate_probe(val)
            except AttributeError:
              pass
            time.sleep(1.0 / (2))
        _samp_rate_probe_thread = threading.Thread(target=_samp_rate_probe_probe)
        _samp_rate_probe_thread.daemon = True
        _samp_rate_probe_thread.start()
        self._rotulo_vazao_tool_bar = Qt.QToolBar(self)

        if lambda x: f'{x:,.0f} bit/s':
            self._rotulo_vazao_formatter = lambda x: f'{x:,.0f} bit/s'
        else:
            self._rotulo_vazao_formatter = lambda x: eng_notation.num_to_str(x)

        self._rotulo_vazao_tool_bar.addWidget(Qt.QLabel("Vazão"))
        self._rotulo_vazao_label = Qt.QLabel(str(self._rotulo_vazao_formatter(self.rotulo_vazao)))
        self._rotulo_vazao_tool_bar.addWidget(self._rotulo_vazao_label)
        self.top_grid_layout.addWidget(self._rotulo_vazao_tool_bar, 6, 0, 1, 2)
        for r in range(6, 7):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._rotulo_bler_tool_bar = Qt.QToolBar(self)

        if None:
            self._rotulo_bler_formatter = None
        else:
            self._rotulo_bler_formatter = lambda x: str(x)

        self._rotulo_bler_tool_bar.addWidget(Qt.QLabel("BLER"))
        self._rotulo_bler_label = Qt.QLabel(str(self._rotulo_bler_formatter(self.rotulo_bler)))
        self._rotulo_bler_tool_bar.addWidget(self._rotulo_bler_label)
        self.top_grid_layout.addWidget(self._rotulo_bler_tool_bar, 5, 0, 1, 1)
        for r in range(5, 6):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._rotulo_baud_tool_bar = Qt.QToolBar(self)

        if lambda x: f'{x:,.0f} baud':
            self._rotulo_baud_formatter = lambda x: f'{x:,.0f} baud'
        else:
            self._rotulo_baud_formatter = lambda x: eng_notation.num_to_str(x)

        self._rotulo_baud_tool_bar.addWidget(Qt.QLabel("Baudrate"))
        self._rotulo_baud_label = Qt.QLabel(str(self._rotulo_baud_formatter(self.rotulo_baud)))
        self._rotulo_baud_tool_bar.addWidget(self._rotulo_baud_label)
        self.top_grid_layout.addWidget(self._rotulo_baud_tool_bar, 7, 0, 1, 2)
        for r in range(7, 8):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._rotulo_amostras_tool_bar = Qt.QToolBar(self)

        if lambda x: f'{x:,.0f} amostras/s':
            self._rotulo_amostras_formatter = lambda x: f'{x:,.0f} amostras/s'
        else:
            self._rotulo_amostras_formatter = lambda x: eng_notation.num_to_str(x)

        self._rotulo_amostras_tool_bar.addWidget(Qt.QLabel("Amostras do RTL-SDR"))
        self._rotulo_amostras_label = Qt.QLabel(str(self._rotulo_amostras_formatter(self.rotulo_amostras)))
        self._rotulo_amostras_tool_bar.addWidget(self._rotulo_amostras_label)
        self.top_grid_layout.addWidget(self._rotulo_amostras_tool_bar, 8, 0, 1, 2)
        for r in range(8, 9):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.interp_fir_filter_xxx_1 = filter.interp_fir_filter_ccc(1, rx_taps/rx_sps)
        self.interp_fir_filter_xxx_1.declare_sample_delay(0)
        self.interp_fir_filter_xxx_0 = filter.interp_fir_filter_ccc(tx_sps, tx_taps)
        self.interp_fir_filter_xxx_0.declare_sample_delay(0)
        self._info_codigo_tool_bar = Qt.QToolBar(self)

        if None:
            self._info_codigo_formatter = None
        else:
            self._info_codigo_formatter = lambda x: str(x)

        self._info_codigo_tool_bar.addWidget(Qt.QLabel("Código"))
        self._info_codigo_label = Qt.QLabel(str(self._info_codigo_formatter(self.info_codigo)))
        self._info_codigo_tool_bar.addWidget(self._info_codigo_label)
        self.top_grid_layout.addWidget(self._info_codigo_tool_bar, 4, 0, 1, 2)
        for r in range(4, 5):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.fir_filter_xxx_0 = filter.fir_filter_ccc(4, firdes.low_pass(1.0, tx_samp_rate, 0.4*rx_samp_rate, 0.1*rx_samp_rate))
        self.fir_filter_xxx_0.declare_sample_delay(0)
        self.fec_extended_tagged_encoder_0 = fec.extended_tagged_encoder(encoder_obj_list=PC_enc, puncpat='11', lentagname="quadro", mtu=1500)
        self.fec_extended_tagged_decoder_0 = self.fec_extended_tagged_decoder_0 = fec_extended_tagged_decoder_0 = fec.extended_tagged_decoder(decoder_obj_list=PC_dec, ann=None, puncpat='11', integration_period=10000, lentagname="quadro", mtu=1500)
        self.epy_block_2 = epy_block_2.blk(bits=bits_numero)
        self.epy_block_0_0 = epy_block_0_0.blk(access_code=access_code, payload_len_in_bits=N, tag_key='quadro', threshold=limiar_ac)
        self.digital_symbol_sync_xx_0 = digital.symbol_sync_cc(
            digital.TED_GARDNER,
            rx_sps,
            0.045,
            1.0,
            1.0,
            0.02,
            1,
            digital.constellation_bpsk().base(),
            digital.IR_MMSE_8TAP,
            128,
            [])
        self.digital_crc32_bb_0_0 = digital.crc32_bb(False, "quadro", False)
        self.digital_crc32_bb_0 = digital.crc32_bb(True, "quadro", False)
        self.digital_costas_loop_cc_0 = digital.costas_loop_cc((2*np.pi/200), 4, False)
        self.digital_constellation_soft_decoder_cf_0 = digital.constellation_soft_decoder_cf(qpsk, -1)
        self.digital_constellation_encoder_bc_0 = digital.constellation_encoder_bc(qpsk)
        self.channels_channel_model_0 = channels.channel_model(
            noise_voltage=noise_v,
            frequency_offset=0.0001,
            epsilon=1.00001,
            taps=[1.0],
            noise_seed=42,
            block_tags=False)
        self.blocks_vector_source_x_0 = blocks.vector_source_b(list(bytes.fromhex(access_code_hex)), True, 1, [])
        self.blocks_unpack_k_bits_bb_0_0 = blocks.unpack_k_bits_bb(8)
        self.blocks_unpack_k_bits_bb_0 = blocks.unpack_k_bits_bb(8)
        self.blocks_throttle2_1 = blocks.throttle( gr.sizeof_gr_complex*1, rx_samp_rate, True, 0 if "auto" == "auto" else max( int(float(0.1) * rx_samp_rate) if "auto" == "time" else int(0.1), 1) )
        self.blocks_stream_to_tagged_stream_0 = blocks.stream_to_tagged_stream(gr.sizeof_char, 1, bits_dados, "quadro")
        self.blocks_stream_mux_1 = blocks.stream_mux(gr.sizeof_char*1, (bits_numero, bits_dados - bits_numero))
        self.blocks_stream_mux_0 = blocks.stream_mux(gr.sizeof_char*1, (sync_len, N))
        self.blocks_pack_k_bits_bb_1 = blocks.pack_k_bits_bb(2)
        self.blocks_multiply_const_vxx_2 = blocks.multiply_const_cc(10**(rfrxgain/20))
        self.blocks_multiply_const_vxx_1 = blocks.multiply_const_cc(10**((rftxgain + iftxgain)/20))
        self.blocks_multiply_const_vxx_0 = blocks.multiply_const_cc(0.5)
        def _bler_probe_probe():
          self.flowgraph_started.wait()
          while True:

            val = self.epy_block_1.resumo()
            try:
              try:
                self.doc.add_next_tick_callback(functools.partial(self.set_bler_probe,val))
              except AttributeError:
                self.set_bler_probe(val)
            except AttributeError:
              pass
            time.sleep(1.0 / (2))
        _bler_probe_thread = threading.Thread(target=_bler_probe_probe)
        _bler_probe_thread.daemon = True
        _bler_probe_thread.start()
        def _baud_rate_probe_probe():
          self.flowgraph_started.wait()
          while True:

            val = self.blocks_probe_rate_0.rate()
            try:
              try:
                self.doc.add_next_tick_callback(functools.partial(self.set_baud_rate_probe,val))
              except AttributeError:
                self.set_baud_rate_probe(val)
            except AttributeError:
              pass
            time.sleep(1.0 / (2))
        _baud_rate_probe_thread = threading.Thread(target=_baud_rate_probe_probe)
        _baud_rate_probe_thread.daemon = True
        _baud_rate_probe_thread.start()
        self.analog_random_uniform_source_x_0 = analog.random_uniform_source_b(0, 256, 42)
        self.analog_agc_xx_0 = analog.agc_cc((1e-6), 1.0, 1.0, 1e3)


        ##################################################
        # Connections
        ##################################################
        self.msg_connect((self.zerar_bler, 'pressed'), (self.epy_block_1, 'zerar'))
        self.connect((self.analog_agc_xx_0, 0), (self.digital_symbol_sync_xx_0, 0))
        self.connect((self.analog_random_uniform_source_x_0, 0), (self.blocks_unpack_k_bits_bb_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.digital_costas_loop_cc_0, 0))
        self.connect((self.blocks_multiply_const_vxx_1, 0), (self.blocks_multiply_const_vxx_2, 0))
        self.connect((self.blocks_multiply_const_vxx_2, 0), (self.channels_channel_model_0, 0))
        self.connect((self.blocks_pack_k_bits_bb_1, 0), (self.digital_constellation_encoder_bc_0, 0))
        self.connect((self.blocks_stream_mux_0, 0), (self.blocks_pack_k_bits_bb_1, 0))
        self.connect((self.blocks_stream_mux_1, 0), (self.blocks_stream_to_tagged_stream_0, 0))
        self.connect((self.blocks_stream_to_tagged_stream_0, 0), (self.digital_crc32_bb_0_0, 0))
        self.connect((self.blocks_throttle2_1, 0), (self.blocks_multiply_const_vxx_1, 0))
        self.connect((self.blocks_unpack_k_bits_bb_0, 0), (self.blocks_stream_mux_1, 1))
        self.connect((self.blocks_unpack_k_bits_bb_0_0, 0), (self.blocks_stream_mux_0, 0))
        self.connect((self.blocks_vector_source_x_0, 0), (self.blocks_unpack_k_bits_bb_0_0, 0))
        self.connect((self.channels_channel_model_0, 0), (self.fir_filter_xxx_0, 0))
        self.connect((self.digital_constellation_encoder_bc_0, 0), (self.interp_fir_filter_xxx_0, 0))
        self.connect((self.digital_constellation_soft_decoder_cf_0, 0), (self.epy_block_0_0, 0))
        self.connect((self.digital_costas_loop_cc_0, 0), (self.blocks_probe_rate_0, 0))
        self.connect((self.digital_costas_loop_cc_0, 0), (self.digital_constellation_soft_decoder_cf_0, 0))
        self.connect((self.digital_crc32_bb_0, 0), (self.blocks_probe_rate_0_1, 0))
        self.connect((self.digital_crc32_bb_0, 0), (self.epy_block_1, 0))
        self.connect((self.digital_crc32_bb_0_0, 0), (self.fec_extended_tagged_encoder_0, 0))
        self.connect((self.digital_symbol_sync_xx_0, 0), (self.blocks_multiply_const_vxx_0, 0))
        self.connect((self.epy_block_0_0, 0), (self.fec_extended_tagged_decoder_0, 0))
        self.connect((self.epy_block_2, 0), (self.blocks_stream_mux_1, 0))
        self.connect((self.fec_extended_tagged_decoder_0, 0), (self.digital_crc32_bb_0, 0))
        self.connect((self.fec_extended_tagged_encoder_0, 0), (self.blocks_stream_mux_0, 1))
        self.connect((self.fir_filter_xxx_0, 0), (self.blocks_probe_rate_0_0, 0))
        self.connect((self.fir_filter_xxx_0, 0), (self.interp_fir_filter_xxx_1, 0))
        self.connect((self.interp_fir_filter_xxx_0, 0), (self.blocks_throttle2_1, 0))
        self.connect((self.interp_fir_filter_xxx_1, 0), (self.analog_agc_xx_0, 0))


    def closeEvent(self, event):
        self.settings = Qt.QSettings("gnuradio/flowgraphs", "qpsk_5g_sim")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_N(self):
        return self.N

    def set_N(self, N):
        self.N = N
        self.set_K(defs.calcular_K(self.R, self.N, self.bits_numero))
        self.set_frozen_pos(np.sort(self.RelSeq[self.RelSeq < self.N][:self.N-self.K]))
        self.set_frozen_val(np.zeros(self.N-self.K, dtype=int))
        self.set_info_codigo(defs.descrever_codigo(self.N, self.K, self.bits_dados, self.bit_rate, self.sync_len))

    def get_R(self):
        return self.R

    def set_R(self, R):
        self.R = R
        self.set_K(defs.calcular_K(self.R, self.N, self.bits_numero))

    def get_rx_args(self):
        return self.rx_args

    def set_rx_args(self, rx_args):
        self.rx_args = rx_args

    def get_tx_args(self):
        return self.tx_args

    def set_tx_args(self, tx_args):
        self.tx_args = tx_args

    def get_bit_rate(self):
        return self.bit_rate

    def set_bit_rate(self, bit_rate):
        self.bit_rate = bit_rate
        self.set_baud_rate(self.bit_rate / 2)
        self.set_info_codigo(defs.descrever_codigo(self.N, self.K, self.bits_dados, self.bit_rate, self.sync_len))

    def get_tx_sps(self):
        return self.tx_sps

    def set_tx_sps(self, tx_sps):
        self.tx_sps = tx_sps
        self.set_tx_rrc_taps(firdes.root_raised_cosine(self.tx_sps, self.tx_samp_rate, self.baud_rate, 0.25, (11*self.tx_sps)))
        self.set_tx_samp_rate(self.baud_rate * self.tx_sps)

    def get_rx_sps(self):
        return self.rx_sps

    def set_rx_sps(self, rx_sps):
        self.rx_sps = rx_sps
        self.set_rx_rrc_taps(firdes.root_raised_cosine(self.rx_sps, self.rx_samp_rate, self.baud_rate, 0.25, (11*self.rx_sps)))
        self.set_rx_samp_rate(self.baud_rate * self.rx_sps)
        self.digital_symbol_sync_xx_0.set_sps(self.rx_sps)
        self.interp_fir_filter_xxx_1.set_taps(self.rx_taps/self.rx_sps)

    def get_bits_numero(self):
        return self.bits_numero

    def set_bits_numero(self, bits_numero):
        self.bits_numero = bits_numero
        self.set_K(defs.calcular_K(self.R, self.N, self.bits_numero))
        self.epy_block_1.bits_numero = self.bits_numero
        self.epy_block_2.bits = self.bits_numero

    def get_baud_rate(self):
        return self.baud_rate

    def set_baud_rate(self, baud_rate):
        self.baud_rate = baud_rate
        self.set_rx_rrc_taps(firdes.root_raised_cosine(self.rx_sps, self.rx_samp_rate, self.baud_rate, 0.25, (11*self.rx_sps)))
        self.set_rx_samp_rate(self.baud_rate * self.rx_sps)
        self.set_tx_rrc_taps(firdes.root_raised_cosine(self.tx_sps, self.tx_samp_rate, self.baud_rate, 0.25, (11*self.tx_sps)))
        self.set_tx_samp_rate(self.baud_rate * self.tx_sps)

    def get_access_code_hex(self):
        return self.access_code_hex

    def set_access_code_hex(self, access_code_hex):
        self.access_code_hex = access_code_hex
        self.set_access_code(defs.bits_do_hex(self.access_code_hex))
        self.blocks_vector_source_x_0.set_data(list(bytes.fromhex(self.access_code_hex)), [])

    def get_tx_samp_rate(self):
        return self.tx_samp_rate

    def set_tx_samp_rate(self, tx_samp_rate):
        self.tx_samp_rate = tx_samp_rate
        self.set_tx_rrc_taps(firdes.root_raised_cosine(self.tx_sps, self.tx_samp_rate, self.baud_rate, 0.25, (11*self.tx_sps)))
        self.fir_filter_xxx_0.set_taps(firdes.low_pass(1.0, self.tx_samp_rate, 0.4*self.rx_samp_rate, 0.1*self.rx_samp_rate))

    def get_rx_samp_rate(self):
        return self.rx_samp_rate

    def set_rx_samp_rate(self, rx_samp_rate):
        self.rx_samp_rate = rx_samp_rate
        self.set_rx_rrc_taps(firdes.root_raised_cosine(self.rx_sps, self.rx_samp_rate, self.baud_rate, 0.25, (11*self.rx_sps)))
        self.blocks_throttle2_1.set_sample_rate(self.rx_samp_rate)
        self.fir_filter_xxx_0.set_taps(firdes.low_pass(1.0, self.tx_samp_rate, 0.4*self.rx_samp_rate, 0.1*self.rx_samp_rate))

    def get_access_code(self):
        return self.access_code

    def set_access_code(self, access_code):
        self.access_code = access_code
        self.set_sync_len(len(self.access_code))

    def get_RelSeq(self):
        return self.RelSeq

    def set_RelSeq(self, RelSeq):
        self.RelSeq = RelSeq
        self.set_frozen_pos(np.sort(self.RelSeq[self.RelSeq < self.N][:self.N-self.K]))

    def get_K(self):
        return self.K

    def set_K(self, K):
        self.K = K
        self.set_bits_dados(self.K - defs.CRC_BITS)
        self.set_frozen_pos(np.sort(self.RelSeq[self.RelSeq < self.N][:self.N-self.K]))
        self.set_frozen_val(np.zeros(self.N-self.K, dtype=int))
        self.set_info_codigo(defs.descrever_codigo(self.N, self.K, self.bits_dados, self.bit_rate, self.sync_len))

    def get_vazao_probe(self):
        return self.vazao_probe

    def set_vazao_probe(self, vazao_probe):
        self.vazao_probe = vazao_probe
        self.set_rotulo_vazao(self.vazao_probe)

    def get_tx_rrc_taps(self):
        return self.tx_rrc_taps

    def set_tx_rrc_taps(self, tx_rrc_taps):
        self.tx_rrc_taps = tx_rrc_taps
        self.set_tx_taps(np.array(self.tx_rrc_taps))

    def get_sync_len(self):
        return self.sync_len

    def set_sync_len(self, sync_len):
        self.sync_len = sync_len
        self.set_info_codigo(defs.descrever_codigo(self.N, self.K, self.bits_dados, self.bit_rate, self.sync_len))

    def get_samp_rate_probe(self):
        return self.samp_rate_probe

    def set_samp_rate_probe(self, samp_rate_probe):
        self.samp_rate_probe = samp_rate_probe
        self.set_rotulo_amostras(self.samp_rate_probe)

    def get_rx_rrc_taps(self):
        return self.rx_rrc_taps

    def set_rx_rrc_taps(self, rx_rrc_taps):
        self.rx_rrc_taps = rx_rrc_taps
        self.set_rx_taps(np.array(self.rx_rrc_taps))

    def get_frozen_val(self):
        return self.frozen_val

    def set_frozen_val(self, frozen_val):
        self.frozen_val = frozen_val

    def get_frozen_pos(self):
        return self.frozen_pos

    def set_frozen_pos(self, frozen_pos):
        self.frozen_pos = frozen_pos

    def get_bler_probe(self):
        return self.bler_probe

    def set_bler_probe(self, bler_probe):
        self.bler_probe = bler_probe
        self.set_rotulo_bler(self.bler_probe)

    def get_bits_dados(self):
        return self.bits_dados

    def set_bits_dados(self, bits_dados):
        self.bits_dados = bits_dados
        self.set_info_codigo(defs.descrever_codigo(self.N, self.K, self.bits_dados, self.bit_rate, self.sync_len))
        self.blocks_stream_to_tagged_stream_0.set_packet_len(self.bits_dados)
        self.blocks_stream_to_tagged_stream_0.set_packet_len_pmt(self.bits_dados)
        self.epy_block_1.bits_por_quadro = self.bits_dados

    def get_baud_rate_probe(self):
        return self.baud_rate_probe

    def set_baud_rate_probe(self, baud_rate_probe):
        self.baud_rate_probe = baud_rate_probe
        self.set_rotulo_baud(self.baud_rate_probe)

    def get_tx_taps(self):
        return self.tx_taps

    def set_tx_taps(self, tx_taps):
        self.tx_taps = tx_taps
        self.interp_fir_filter_xxx_0.set_taps(self.tx_taps)

    def get_rx_taps(self):
        return self.rx_taps

    def set_rx_taps(self, rx_taps):
        self.rx_taps = rx_taps
        self.interp_fir_filter_xxx_1.set_taps(self.rx_taps/self.rx_sps)

    def get_rotulo_vazao(self):
        return self.rotulo_vazao

    def set_rotulo_vazao(self, rotulo_vazao):
        self.rotulo_vazao = rotulo_vazao
        Qt.QMetaObject.invokeMethod(self._rotulo_vazao_label, "setText", Qt.Q_ARG("QString", str(self._rotulo_vazao_formatter(self.rotulo_vazao))))

    def get_rotulo_bler(self):
        return self.rotulo_bler

    def set_rotulo_bler(self, rotulo_bler):
        self.rotulo_bler = rotulo_bler
        Qt.QMetaObject.invokeMethod(self._rotulo_bler_label, "setText", Qt.Q_ARG("QString", str(self._rotulo_bler_formatter(self.rotulo_bler))))

    def get_rotulo_baud(self):
        return self.rotulo_baud

    def set_rotulo_baud(self, rotulo_baud):
        self.rotulo_baud = rotulo_baud
        Qt.QMetaObject.invokeMethod(self._rotulo_baud_label, "setText", Qt.Q_ARG("QString", str(self._rotulo_baud_formatter(self.rotulo_baud))))

    def get_rotulo_amostras(self):
        return self.rotulo_amostras

    def set_rotulo_amostras(self, rotulo_amostras):
        self.rotulo_amostras = rotulo_amostras
        Qt.QMetaObject.invokeMethod(self._rotulo_amostras_label, "setText", Qt.Q_ARG("QString", str(self._rotulo_amostras_formatter(self.rotulo_amostras))))

    def get_rftxgain(self):
        return self.rftxgain

    def set_rftxgain(self, rftxgain):
        self.rftxgain = rftxgain
        self.blocks_multiply_const_vxx_1.set_k(10**((self.rftxgain + self.iftxgain)/20))

    def get_rfrxgain(self):
        return self.rfrxgain

    def set_rfrxgain(self, rfrxgain):
        self.rfrxgain = rfrxgain
        self.blocks_multiply_const_vxx_2.set_k(10**(self.rfrxgain/20))

    def get_qpsk(self):
        return self.qpsk

    def set_qpsk(self, qpsk):
        self.qpsk = qpsk
        self.digital_constellation_encoder_bc_0.set_constellation(self.qpsk)
        self.digital_constellation_soft_decoder_cf_0.set_constellation(self.qpsk)

    def get_noise_v(self):
        return self.noise_v

    def set_noise_v(self, noise_v):
        self.noise_v = noise_v
        self.channels_channel_model_0.set_noise_voltage(self.noise_v)

    def get_limiar_ac(self):
        return self.limiar_ac

    def set_limiar_ac(self, limiar_ac):
        self.limiar_ac = limiar_ac
        self.epy_block_0_0.threshold = self.limiar_ac

    def get_info_codigo(self):
        return self.info_codigo

    def set_info_codigo(self, info_codigo):
        self.info_codigo = info_codigo
        Qt.QMetaObject.invokeMethod(self._info_codigo_label, "setText", Qt.Q_ARG("QString", str(self._info_codigo_formatter(self.info_codigo))))

    def get_iftxgain(self):
        return self.iftxgain

    def set_iftxgain(self, iftxgain):
        self.iftxgain = iftxgain
        self.blocks_multiply_const_vxx_1.set_k(10**((self.rftxgain + self.iftxgain)/20))

    def get_freq(self):
        return self.freq

    def set_freq(self, freq):
        self.freq = freq

    def get_PC_enc(self):
        return self.PC_enc

    def set_PC_enc(self, PC_enc):
        self.PC_enc = PC_enc

    def get_PC_dec(self):
        return self.PC_dec

    def set_PC_dec(self, PC_dec):
        self.PC_dec = PC_dec



def argument_parser():
    description = 'Enlace QPSK com código polar (5G NR) e medidor de BLER por numeração de quadros. Convertido do qpsk_5g_hw.py. O número do quadro sai do bloco Contador e é inserido na frente dos dados (não sobrescreve nada).'
    parser = ArgumentParser(description=description)
    parser.add_argument(
        "--N", dest="N", type=intx, default=1024,
        help="Set Bits codificados por bloco N (potência de 2 até 1024) [default=%(default)r]")
    parser.add_argument(
        "--R", dest="R", type=str, default='1/2',
        help="Set Taxa do código R = K/N (ex.: 1/2, 0.1, 1/3) [default=%(default)r]")
    parser.add_argument(
        "--rx-args", dest="rx_args", type=str, default='rtl=0',
        help="Set Argumentos osmosdr do RX [default=%(default)r]")
    parser.add_argument(
        "--tx-args", dest="tx_args", type=str, default='hackrf=0',
        help="Set Argumentos osmosdr do TX [default=%(default)r]")
    return parser


def main(top_block_cls=qpsk_5g_sim, options=None):
    if options is None:
        options = argument_parser().parse_args()

    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls(N=options.N, R=options.R, rx_args=options.rx_args, tx_args=options.tx_args)

    tb.start()
    tb.flowgraph_started.set()

    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()

if __name__ == '__main__':
    main()
