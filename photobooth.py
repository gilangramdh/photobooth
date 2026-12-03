import cv2
import os
import time
from datetime import datetime
import numpy as np
import tkinter as tk
from tkinter import messagebox, filedialog
from PIL import Image, ImageTk

class PhotoBoothApp:
    def __init__(self, window):
        self.window = window
        self.window.title("Python Cool Photo Booth")
        self.window.geometry("800x950")
        self.window.configure(bg="#1e1e2e")

        # Inisialisasi Kamera
        self.cap = cv2.VideoCapture(0)
        self.current_filter = "Normal"
        self.is_counting_down = False
        self.countdown_val = 0
        
        # Menyimpan referensi objek gambar galeri agar tidak terhapus garbage collector
        self.gallery_images = []
        self.photo_paths = []

        # Folder Penyimpanan Hasil Foto
        self.output_dir = "hasil_foto"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

        # UI: Judul Aplikasi
        title_label = tk.Label(window, text="📸 PHOTO BOOTH 📸", font=("Helvetica", 18, "bold"), fg="#cdd6f4", bg="#1e1e2e")
        title_label.pack(pady=10)

        # UI: Layar Utama Kamera
        self.canvas = tk.Canvas(window, width=640, height=400, bg="#11111b", highlightthickness=0)
        self.canvas.pack()

        # UI: Control Panel (Filter, Tombol Potret, Undo & Unduh Semua)
        control_frame = tk.Frame(window, bg="#1e1e2e")
        control_frame.pack(fill="x", pady=10, padx=20)

        # Pilihan Filter
        tk.Label(control_frame, text="Filter:", font=("Helvetica", 10, "bold"), fg="#cdd6f4", bg="#1e1e2e").pack(side="left", padx=5)
        
        self.filter_var = tk.StringVar(value="Normal")
        filters = ["Normal", "Grayscale", "Sepia", "Invert"]
        for f in filters:
            rb = tk.Radiobutton(control_frame, text=f, value=f, variable=self.filter_var, 
                                command=self.update_filter, bg="#1e1e2e", fg="#cdd6f4", 
                                selectcolor="#313244", activebackground="#1e1e2e", activeforeground="#cdd6f4")
            rb.pack(side="left", padx=3)

        # Tombol Unduh Semua
        self.btn_download_all = tk.Button(control_frame, text="📥 UNDUH SEMUA", font=("Helvetica", 10, "bold"), 
                                          bg="#89b4fa", fg="#11111b", activebackground="#b4befe",
                                          padx=8, pady=4, command=self.download_all_photos)
        self.btn_download_all.pack(side="right", padx=5)

        # Tombol Undo (Hapus Foto Terakhir)
        self.btn_undo = tk.Button(control_frame, text="↩️ UNDO", font=("Helvetica", 10, "bold"), 
                                   bg="#f38ba8", fg="#11111b", activebackground="#f5e0dc",
                                   padx=8, pady=4, command=self.undo_last_photo)
        self.btn_undo.pack(side="right", padx=5)

        # Tombol Potret
        self.btn_capture = tk.Button(control_frame, text="📷 POTRET (3s)", font=("Helvetica", 10, "bold"), 
                                     bg="#a6e3a1", fg="#11111b", activebackground="#94e2d5",
                                     padx=10, pady=4, command=self.start_countdown)
        self.btn_capture.pack(side="right", padx=5)

        # ==========================================
        # UI: Area Galeri Foto (Bisa Di-scroll & Dilihat)
        # ==========================================
        gallery_frame = tk.LabelFrame(window, text=" Galeri Foto Terbaru (Klik untuk Membuka & Unduh Satuan) ", font=("Helvetica", 11, "bold"), 
                                      fg="#cdd6f4", bg="#1e1e2e", bd=1, relief="solid")
        gallery_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # Canvas & Scrollbar untuk Scroll Galeri
        self.gal_canvas = tk.Canvas(gallery_frame, bg="#1e1e2e", highlightthickness=0)
        self.scrollbar = tk.Scrollbar(gallery_frame, orient="vertical", command=self.gal_canvas.yview)
        self.scrollable_frame = tk.Frame(self.gal_canvas, bg="#1e1e2e")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.gal_canvas.configure(scrollregion=self.gal_canvas.bbox("all"))
        )

        self.gal_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.gal_canvas.configure(yscrollcommand=self.scrollbar.set)

        self.gal_canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Label Teks Petunjuk Awal di Galeri
        self.placeholder_label = tk.Label(self.scrollable_frame, text="Belum ada foto yang diambil", 
                                          font=("Helvetica", 10, "italic"), fg="#a6adc8", bg="#1e1e2e")
        self.placeholder_label.pack(expand=True, pady=20, padx=20)

        # Loop Video Utama
        self.update_frame()
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)

    def update_filter(self):
        self.current_filter = self.filter_var.get()

    def apply_filter(self, frame):
        if self.current_filter == "Grayscale":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        elif self.current_filter == "Sepia":
            kernel = np.array([[0.272, 0.534, 0.131],
                               [0.349, 0.686, 0.168],
                               [0.393, 0.769, 0.189]])
            sepia = cv2.transform(frame, kernel)
            return np.clip(sepia, 0, 255).astype(np.uint8)
        elif self.current_filter == "Invert":
            return cv2.bitwise_not(frame)
        return frame

    def start_countdown(self):
        if not self.is_counting_down:
            self.is_counting_down = True
            self.btn_capture.config(state="disabled")
            self.run_countdown(3)

    def run_countdown(self, count):
        self.countdown_val = count
        if count > 0:
            self.window.after(1000, self.run_countdown, count - 1)
        else:
            self.take_photo()

    def take_photo(self):
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)
            filtered_frame = self.apply_filter(frame)
            
            # Efek Flash
            self.canvas.config(bg="white")
            self.window.update()
            time.sleep(0.05)
            self.canvas.config(bg="#11111b")

            # Simpan File Foto Otomatis ke folder
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(self.output_dir, f"photobooth_{timestamp}.jpg")
            cv2.imwrite(filename, filtered_frame)
            print(f"Foto berhasil disimpan: {filename}")

            # Tambahkan ke Galeri Tampilan
            self.add_photo_to_gallery(filename, filtered_frame)

        self.is_counting_down = False
        self.btn_capture.config(state="normal")

    def add_photo_to_gallery(self, filepath, frame_bgr):
        # Hilangkan teks placeholder jika ini foto pertama
        if len(self.photo_paths) == 0:
            self.placeholder_label.pack_forget()

        self.photo_paths.append(filepath)

        rgb_img = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb_img)
        pil_img.thumbnail((160, 120))  # Ukuran thumbnail kecil di galeri
        
        imgtk = ImageTk.PhotoImage(image=pil_img)
        self.gallery_images.append(imgtk)

        # Buat tombol/label gambar agar bisa diklik untuk melihat foto ukuran besar
        img_btn = tk.Button(self.scrollable_frame, image=imgtk, bg="#313244", bd=2,
                            command=lambda path=filepath: self.open_image_preview(path))
        img_btn.pack(side="left", padx=5, pady=5)

    def open_image_preview(self, filepath):
        """Membuka jendela pop-up untuk melihat dan mengunduh foto satuan"""
        preview_win = tk.Toplevel(self.window)
        preview_win.title(f"Pratinjau Foto: {os.path.basename(filepath)}")
        preview_win.configure(bg="#1e1e2e")

        # Load gambar asli
        img_cv = cv2.imread(filepath)
        img_rgb = cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(img_rgb)
        
        # Batasi ukuran maksimal jendela preview jika terlalu besar
        pil_img.thumbnail((640, 480))
        imgtk = ImageTk.PhotoImage(image=pil_img)

        lbl = tk.Label(preview_win, image=imgtk, bg="#1e1e2e")
        lbl.image = imgtk  # Referensi agar tidak terhapus garbage collector
        lbl.pack(padx=15, pady=15)

        info_lbl = tk.Label(preview_win, text=f"Tersimpan di folder: {filepath}", font=("Helvetica", 9), fg="#a6adc8", bg="#1e1e2e")
        info_lbl.pack(pady=(0, 10))

        # Tombol Unduh Satuan / Simpan ke Lokasi Lain
        btn_download = tk.Button(
            preview_win, text="📥 Unduh Foto Ini...", 
            font=("Helvetica", 10, "bold"), bg="#89b4fa", fg="#11111b",
            padx=10, pady=5, command=lambda: self.download_single_photo(filepath)
        )
        btn_download.pack(pady=(0, 15))

    def download_single_photo(self, filepath):
        """Fungsi untuk mengunduh/menyimpan satu foto pilihan ke direktori tujuan pengguna"""
        save_path = filedialog.asksaveasfilename(
            defaultextension=".jpg",
            initialfile=os.path.basename(filepath),
            filetypes=[("JPEG files", "*.jpg"), ("PNG files", "*.png"), ("All files", "*.*")]
        )
        if save_path:
            img_cv = cv2.imread(filepath)
            cv2.imwrite(save_path, img_cv)
            messagebox.showinfo("Sukses", f"Foto berhasil diunduh ke:\n{save_path}")

    def download_all_photos(self):
        """Fungsi untuk mengunduh semua foto yang ada di galeri ke folder pilihan pengguna"""
        if not self.photo_paths:
            messagebox.showwarning("Peringatan", "Belum ada foto yang tersedia untuk diunduh!")
            return

        # Meminta pengguna memilih folder tujuan
        dest_dir = filedialog.askdirectory(title="Pilih Folder untuk Menyimpan Semua Foto")
        if dest_dir:
            success_count = 0
            for filepath in self.photo_paths:
                if os.path.exists(filepath):
                    filename = os.path.basename(filepath)
                    dest_path = os.path.join(dest_dir, filename)
                    img_cv = cv2.imread(filepath)
                    cv2.imwrite(dest_path, img_cv)
                    success_count += 1
            
            messagebox.showinfo("Sukses", f"Berhasil mengunduh {success_count} foto ke folder:\n{dest_dir}")

    def undo_last_photo(self):
        if self.photo_paths:
            # Hapus file fisik terakhir
            latest_file = self.photo_paths.pop()
            if os.path.exists(latest_file):
                os.remove(latest_file)
                print(f"Foto berhasil dihapus: {latest_file}")

            # Hapus widget tombol gambar terakhir dari UI galeri
            if self.scrollable_frame.winfo_children():
                last_widget = self.scrollable_frame.winfo_children()[-1]
                last_widget.destroy()
                self.gallery_images.pop()

            # Jika galeri kosong kembali, tampilkan placeholder lagi
            if not self.photo_paths:
                self.placeholder_label.pack(expand=True, pady=20, padx=20)
        else:
            messagebox.showinfo("Informasi", "Tidak ada foto untuk dihapus!")

    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)
            filtered_frame = self.apply_filter(frame)

            # Angka Hitung Mundur
            if self.is_counting_down and self.countdown_val > 0:
                cv2.putText(filtered_frame, str(self.countdown_val), (280, 230),
                            cv2.FONT_HERSHEY_SIMPLEX, 4, (0, 255, 255), 8, cv2.LINE_AA)

            # Penyesuaian Ukuran Kamera Utama
            resized_frame = cv2.resize(filtered_frame, (640, 400))
            cv2_image = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(cv2_image)
            imgtk = ImageTk.PhotoImage(image=pil_image)

            self.canvas.create_image(0, 0, anchor="nw", image=imgtk)
            self.canvas.imgtk = imgtk

        self.window.after(15, self.update_frame)

    def on_close(self):
        if self.cap.isOpened():
            self.cap.release()
        self.window.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = PhotoBoothApp(root)
    root.mainloop()