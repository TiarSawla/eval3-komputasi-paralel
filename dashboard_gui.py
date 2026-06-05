import sys
import random
import time
import multiprocessing
from queue import Empty

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QLabel, 
                             QHBoxLayout, QVBoxLayout, QSizePolicy)
from PyQt5.QtCore import Qt, QTimer
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# ----------------------------------------------------
# KOMPONEN VISUAL (WIDGETS) - TEMA RUBY RED
# ----------------------------------------------------

class LEDIndicator(QWidget):
    def __init__(self, size=16):
        super().__init__()
        self.setFixedSize(size, size)
        self.set_color("#450A0A") 

    def set_color(self, hex_color):
        self.setStyleSheet(f"""
            background-color: {hex_color}; 
            border-radius: 8px; 
            border: 1px solid #FCA5A5;
        """)

# --- DESAIN BARU: TRACKER PAKET E-COMMERCE ---
class TrackerNode(QLabel):
    """Lingkaran indikator stasiun (seperti titik di peta/lacak paket)"""
    def __init__(self, icon):
        super().__init__(icon)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedSize(50, 50) # Membuatnya menjadi bujur sangkar sempurna untuk lingkaran
        self.set_state(False)

    def set_state(self, active=False):
        if active:
            # Menyala: Lingkaran Merah terang dengan ikon besar
            self.setStyleSheet("background-color: #DC2626; color: #FFFFFF; border-radius: 25px; font-size: 24px; border: 3px solid #FECACA;")
        else:
            # Mati: Lingkaran gelap
            self.setStyleSheet("background-color: #450A0A; color: #7F1D1D; border-radius: 25px; font-size: 18px; border: 2px solid #7F1D1D;")

class TrackerLine(QFrame):
    """Garis penghubung antar titik (Queue)"""
    def __init__(self):
        super().__init__()
        self.setFixedHeight(6) # Garis tipis
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.set_state(False)

    def set_state(self, active=False):
        if active:
            # Garis menyala Kuning Emas
            self.setStyleSheet("background-color: #FBBF24; border-radius: 3px;")
        else:
            # Garis gelap
            self.setStyleSheet("background-color: #7F1D1D; border-radius: 3px;")
# ---------------------------------------------

class ItemCard(QFrame):
    def __init__(self, display_name):
        super().__init__()
        self.setStyleSheet("background-color: #270606; border: 1px solid #7F1D1D; border-radius: 12px;")
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        self.name_label = QLabel(display_name)
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setStyleSheet("color: #FECACA; font-size: 14px; font-weight: 800; border: none;")
        
        self.qty_label = QLabel("0")
        self.qty_label.setAlignment(Qt.AlignCenter)
        self.qty_label.setStyleSheet("color: #EF4444; font-size: 38px; font-weight: bold; border: none;")
        
        self.kemasan_val = QLabel("KECIL | Rak Depan")
        self.kemasan_val.setAlignment(Qt.AlignCenter)
        self.kemasan_val.setStyleSheet("color: #F87171; font-weight: bold; font-size: 12px; border: none;")
        
        layout.addWidget(self.name_label)
        layout.addWidget(self.qty_label)
        layout.addWidget(self.kemasan_val)

    def update_data(self, qty, kemasan, lokasi):
        self.qty_label.setText(f"{qty}")
        self.kemasan_val.setText(f"{kemasan} | {lokasi}")
        
        if kemasan == "KECIL": color = "#34D399"
        elif kemasan == "SEDANG": color = "#FBBF24"
        else: color = "#EF4444"
        
        self.kemasan_val.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 12px; border: none;")

class RealtimeChart(FigureCanvas):
    def __init__(self):
        self.fig = Figure(figsize=(8, 3), facecolor='#1A0505')
        self.axes = self.fig.add_subplot(111)
        self.axes.set_facecolor('#270606')
        
        for spine in self.axes.spines.values():
            spine.set_color('#7F1D1D')
        self.axes.tick_params(colors='#FCA5A5')
        self.axes.grid(True, color='#450A0A', linestyle='-', linewidth=1)
        self.axes.set_title("Trend Kedatangan Stok Real-Time", color='#FECACA', fontsize=11, fontweight='bold')
        
        super().__init__(self.fig)
        self.history = {"item1": [0]*10, "item2": [0]*10, "item3": [0]*10, "item4": [0]*10}
        self.lines = {}
        
        colors = ["#EF4444", "#F97316", "#F43F5E", "#FBBF24"] 
        labels = ["Keripik", "Dodol", "Bolu", "Kopi"]
        
        for i, item in enumerate(["item1", "item2", "item3", "item4"]):
            self.lines[item], = self.axes.plot(range(10), self.history[item], color=colors[i], linewidth=2.5, label=labels[i])
            
        self.axes.legend(loc='upper right', fontsize=8, facecolor='#270606', edgecolor='#7F1D1D', labelcolor='#FECACA')
        self.axes.set_ylim(0, 110)

    def update_chart(self, data):
        for item in ["item1", "item2", "item3", "item4"]:
            val = data.get(item, {}).get("qty", 0)
            self.history[item].pop(0)
            self.history[item].append(val)
            self.lines[item].set_ydata(self.history[item])
        self.draw()

# ----------------------------------------------------
# JENDELA UTAMA DASHBOARD
# ----------------------------------------------------

class DashboardWindow(QMainWindow):
    def __init__(self, queue_in=None):
        super().__init__()
        self.queue_in = queue_in
        self.setWindowTitle("Sistem Distribusi Toko Oleh-Oleh (Parallel Computing)")
        self.resize(1100, 750)
        
        self.setStyleSheet("background-color: #1A0505;")
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # --- HEADER ---
        header_layout = QVBoxLayout()
        title = QLabel("📦 DASHBOARD TOKO OLEH-OLEH")
        title.setStyleSheet("color: #EF4444; font-size: 26px; font-weight: 900;")
        title.setAlignment(Qt.AlignCenter)
        subtitle = QLabel("Evaluasi 3 - Sistem Terdistribusi & Komputasi Paralel")
        subtitle.setStyleSheet("color: #FCA5A5; font-size: 14px; font-weight: bold; margin-bottom: 5px;")
        subtitle.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        main_layout.addLayout(header_layout)
        
        # --- BAGIAN 1: KARTU ITEM ---
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)
        self.cards = {
            "item1": ItemCard("Keripik Tempe"),
            "item2": ItemCard("Dodol Garut"),
            "item3": ItemCard("Bolu Susu"),
            "item4": ItemCard("Kopi Jabar")
        }
        for key in ["item1", "item2", "item3", "item4"]:
            cards_layout.addWidget(self.cards[key])
        main_layout.addLayout(cards_layout, stretch=2)
        
        # --- BAGIAN 2: GRAFIK & STATUS ---
        middle_layout = QHBoxLayout()
        middle_layout.setSpacing(15)
        
        chart_container = QFrame()
        chart_container.setStyleSheet("background-color: #270606; border: 1px solid #7F1D1D; border-radius: 12px;")
        chart_layout = QVBoxLayout(chart_container)
        self.chart = RealtimeChart()
        chart_layout.addWidget(self.chart)
        middle_layout.addWidget(chart_container, stretch=3)
        
        led_panel = QFrame()
        led_panel.setStyleSheet("background-color: #270606; border: 1px solid #7F1D1D; border-radius: 12px;")
        led_layout = QVBoxLayout(led_panel)
        
        status_title = QLabel("STATUS PROSES OS")
        status_title.setStyleSheet("color: #FECACA; font-weight: bold; font-size: 14px; border: none;")
        status_title.setAlignment(Qt.AlignCenter)
        led_layout.addWidget(status_title)
        led_layout.addSpacing(10)
        
        self.led_a, self.led_b, self.led_c, self.led_d = LEDIndicator(), LEDIndicator(), LEDIndicator(), LEDIndicator()
        
        for led, txt in [(self.led_a, "Penerimaan"), (self.led_b, "QC Paralel"), 
                         (self.led_c, "Alokasi"), (self.led_d, "Dashboard UI")]:
            r = QHBoxLayout()
            r.addWidget(led)
            l = QLabel(txt)
            l.setStyleSheet("color: #FCA5A5; font-weight: bold; border: none; font-size: 12px;")
            r.addWidget(l)
            r.addStretch()
            led_layout.addLayout(r)
        
        middle_layout.addWidget(led_panel, stretch=1)
        main_layout.addLayout(middle_layout, stretch=4)
        
        # --- BAGIAN 3: PIPELINE TRACKER (DESAIN BARU E-COMMERCE STYLE) ---
        pipeline_panel = QFrame()
        pipeline_panel.setStyleSheet("background-color: #270606; border: 1px solid #7F1D1D; border-radius: 12px;")
        pipeline_layout = QVBoxLayout(pipeline_panel)
        
        pipe_title = QLabel("LIVE TRACKING ALIRAN DATA")
        pipe_title.setStyleSheet("color: #FECACA; font-weight: bold; font-size: 12px; border: none;")
        pipeline_layout.addWidget(pipe_title)
        
        # Layout untuk Lingkaran dan Garis
        tracker_visual_layout = QHBoxLayout()
        tracker_visual_layout.setContentsMargins(30, 10, 30, 0)
        
        self.node_a_circle = TrackerNode("📥")
        self.line_q1 = TrackerLine()
        self.node_b_circle = TrackerNode("⚙️")
        self.line_q2 = TrackerLine()
        self.node_c_circle = TrackerNode("📦")
        self.line_q3 = TrackerLine()
        self.node_d_circle = TrackerNode("💻")
        
        tracker_visual_layout.addWidget(self.node_a_circle)
        tracker_visual_layout.addWidget(self.line_q1)
        tracker_visual_layout.addWidget(self.node_b_circle)
        tracker_visual_layout.addWidget(self.line_q2)
        tracker_visual_layout.addWidget(self.node_c_circle)
        tracker_visual_layout.addWidget(self.line_q3)
        tracker_visual_layout.addWidget(self.node_d_circle)
        
        # Layout untuk Teks Keterangan di bawah Lingkaran
        tracker_text_layout = QHBoxLayout()
        tracker_text_layout.setContentsMargins(20, 5, 20, 10)
        
        labels = ["Penerimaan", "QC Paralel", "Alokasi Rak", "Sistem Monitor"]
        for txt in labels:
            lbl = QLabel(txt)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("color: #FCA5A5; font-size: 11px; font-weight: bold; border: none;")
            tracker_text_layout.addWidget(lbl)
            
        pipeline_layout.addLayout(tracker_visual_layout)
        pipeline_layout.addLayout(tracker_text_layout)
        
        main_layout.addWidget(pipeline_panel, stretch=1)

        # === LOGIKA TIMER ===
        self.queue_timer = QTimer(self)
        self.queue_timer.timeout.connect(self.check_queue)
        if self.queue_in:
            self.queue_timer.start(100)
            self.led_a.set_color("#EF4444")
            self.led_b.set_color("#EF4444")
            self.led_c.set_color("#EF4444")
            self.led_d.set_color("#EF4444")

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.animate_flow)
        self.anim_step = 0
        self.anim_data = None

    def check_queue(self):
        if self.queue_in:
            try:
                data = self.queue_in.get_nowait()
                self.anim_data = data
                self.anim_step = 0
                self.anim_timer.start(150)
            except Empty:
                pass

    def animate_flow(self):
        # Reset tracker
        for element in [self.node_a_circle, self.line_q1, self.node_b_circle, self.line_q2, self.node_c_circle, self.line_q3, self.node_d_circle]:
            element.set_state(False)
            
        # Urutan Animasi Tracker
        if self.anim_step == 0: 
            self.node_a_circle.set_state(True); self.led_a.set_color("#FCA5A5")
        elif self.anim_step == 1: 
            self.line_q1.set_state(True)
        elif self.anim_step == 2: 
            self.node_b_circle.set_state(True); self.led_b.set_color("#FCA5A5")
        elif self.anim_step == 3: 
            self.line_q2.set_state(True)
        elif self.anim_step == 4: 
            self.node_c_circle.set_state(True); self.led_c.set_color("#FCA5A5")
        elif self.anim_step == 5: 
            self.line_q3.set_state(True)
        elif self.anim_step == 6: 
            self.node_d_circle.set_state(True); self.led_d.set_color("#FCA5A5")
            self.update_ui(self.anim_data)
        else:
            self.anim_timer.stop()
            for led in [self.led_a, self.led_b, self.led_c, self.led_d]: 
                led.set_color("#EF4444")
        self.anim_step += 1

    def update_ui(self, data):
        for item, card in self.cards.items():
            info = data.get(item, {})
            card.update_data(info.get("qty", 0), info.get("kemasan", "KECIL"), info.get("lokasi", "Rak Depan"))
        self.chart.update_chart(data)

class DashboardApp:
    def __init__(self, queue_in=None):
        self.queue_in = queue_in
        
    def run(self):
        app = QApplication.instance() or QApplication(sys.argv)
        app.setStyle("Fusion")
        self.window = DashboardWindow(self.queue_in)
        self.window.show()
        sys.exit(app.exec_())