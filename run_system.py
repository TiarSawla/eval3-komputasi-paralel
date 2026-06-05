import time
import random
import multiprocessing
from dashboard_gui import DashboardApp

# --- FUNGSI PARALEL UNTUK NODE B ---
def proses_qc_paralel(item_data):
    """Fungsi ini berjalan di core CPU berbeda secara bersamaan."""
    item_id, qty = item_data
    if qty < 30: kemasan = "KECIL"
    elif qty < 70: kemasan = "SEDANG"
    else: kemasan = "BESAR"
    time.sleep(0.1) # Simulasi waktu inspeksi QC
    return item_id, {"qty": qty, "kemasan": kemasan}

# --- DEFINISI NODE ---
def loop_penerimaan(q_out, stop_event):
    """NODE A: Supplier datang membawa barang"""
    print("[NODE A] Penerimaan Aktif")
    while not stop_event.is_set():
        data_mentah = {
            "item1": random.randint(10, 100), # Keripik
            "item2": random.randint(10, 100), # Dodol
            "item3": random.randint(10, 100), # Bolu
            "item4": random.randint(10, 100)  # Kopi
        }
        q_out.put(data_mentah)
        time.sleep(2) # Interval supplier datang

def loop_qc_kemasan(q_in, q_out, stop_event):
    """NODE B: Mengecek kemasan menggunakan Multiprocessing Pool (Komputasi Paralel)"""
    print("[NODE B] QC Paralel Aktif")
    pool = multiprocessing.Pool(processes=4)
    while not stop_event.is_set():
        try:
            data = q_in.get(timeout=1)
            # Paralelisasi perhitungan ke 4 Core
            hasil = pool.map(proses_qc_paralel, data.items())
            q_out.put(dict(hasil))
        except multiprocessing.queues.Empty:
            continue
    pool.close()
    pool.join()

def loop_alokasi(q_in, q_out, stop_event):
    """NODE C: Menentukan lokasi barang ditaruh"""
    print("[NODE C] Alokasi Aktif")
    while not stop_event.is_set():
        try:
            data = q_in.get(timeout=1)
            data_final = {}
            for item, info in data.items():
                if info["kemasan"] == "KECIL": lokasi = "Rak Depan Kasir"
                elif info["kemasan"] == "SEDANG": lokasi = "Etalase Utama"
                else: lokasi = "Gudang Belakang"
                data_final[item] = {"qty": info["qty"], "kemasan": info["kemasan"], "lokasi": lokasi}
            q_out.put(data_final)
        except multiprocessing.queues.Empty:
            continue

def start_system():
    # 1. Siapkan Antrean (Queue)
    q1 = multiprocessing.Queue()
    q2 = multiprocessing.Queue()
    q3 = multiprocessing.Queue()
    stop_event = multiprocessing.Event()

    # 2. Siapkan Node (Process)
    p1 = multiprocessing.Process(target=loop_penerimaan, args=(q1, stop_event))
    p2 = multiprocessing.Process(target=loop_qc_kemasan, args=(q1, q2, stop_event))
    p3 = multiprocessing.Process(target=loop_alokasi, args=(q2, q3, stop_event))

    # 3. Jalankan Node Background
    p1.start(); p2.start(); p3.start()

    # 4. Jalankan GUI Dashboard di Thread Utama (Node D)
    try:
        app = DashboardApp(queue_in=q3)
        app.run()
    except KeyboardInterrupt:
        pass
    finally:
        print("\nMematikan Sistem...")
        stop_event.set()
        p1.terminate(); p2.terminate(); p3.terminate()
        p1.join(); p2.join(); p3.join()
        print("Sistem Berhenti.")

if __name__ == "__main__":
    multiprocessing.freeze_support()
    start_system()