import multiprocessing
from run_system import start_system

def main():
    print("=" * 50)
    print("INISIALISASI SISTEM DISTRIBUSI TOKO OLEH-OLEH")
    print("=" * 50)
    # Memanggil logika utama dari run_system.py
    start_system()

if __name__ == "__main__":
    # Proteksi wajib untuk multiprocessing di Windows
    multiprocessing.freeze_support()
    main()