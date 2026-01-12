import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
from ringkasan import proses_ringkasan_excel

class RingkasanApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Mesin Peringkasan Abstrak KKP")
        self.root.geometry("1000x700")

        self.setup_styles()

        main_frame = ttk.Frame(root, padding="20")
        main_frame.pack(fill="both", expand=True)

        title_lbl = ttk.Label(main_frame, text="Sistem Peringkas Teks Otomatis", style="MainTitle.TLabel")
        title_lbl.pack(anchor="center", pady=(0, 25))

        input_frame = ttk.LabelFrame(main_frame, text="Input File", padding="15")
        input_frame.pack(fill="x", pady=(0, 20))
        file_frame = ttk.Frame(input_frame)
        file_frame.pack(fill="x", expand=True)
        
        self.btn_browse = ttk.Button(file_frame, text="📂 Pilih File Excel", command=self.browse_file)
        self.btn_browse.pack(side="left", padx=(0, 10))

        self.label_file = ttk.Label(file_frame, text="Belum ada file yang dipilih", font=("Segoe UI", 10, "italic"), foreground="gray")
        self.label_file.pack(side="left", fill="x", padx=5)

        self.btn_process = ttk.Button(file_frame, text="⚙️ Mulai Proses", command=self.start_process, state="disabled")
        self.btn_process.pack(side="right")

        stats_frame = ttk.LabelFrame(main_frame, text="Statistik Ringkasan", padding="15")
        stats_frame.pack(fill="x", pady=(0, 20))
        
        self.lbl_total_abstrak = self.create_stat_label(stats_frame, "Total Abstrak", "-", 0, 0)
        self.lbl_total_kalimat = self.create_stat_label(stats_frame, "Total Kalimat", "-", 0, 1)
        self.lbl_total_kata = self.create_stat_label(stats_frame, "Total Kata", "-", 0, 2)
        self.lbl_threshold = self.create_stat_label(stats_frame, "Threshold", "-", 0, 3)
        
        for i in range(4):
            stats_frame.columnconfigure(i, weight=1)

        result_container = ttk.LabelFrame(main_frame, text="Hasil Pembobotan Kalimat", padding="10")
        result_container.pack(fill="both", expand=True)

        paned_window = ttk.PanedWindow(result_container, orient="vertical")
        paned_window.pack(fill="both", expand=True)

        tree_frame = ttk.Frame(paned_window)
        paned_window.add(tree_frame, weight=3)

        columns = ("kalimat", "bobot")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Custom.Treeview")
        self.tree.heading("kalimat", text="Kalimat")
        self.tree.heading("bobot", text="Bobot")
        
        self.tree.column("kalimat", width=700, anchor="w")
        self.tree.column("bobot", width=150, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.tag_configure("odd", background="#f9f9f9")
        self.tree.tag_configure("even", background="#ffffff")

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        detail_frame = ttk.LabelFrame(paned_window, text="Detail Kalimat (Baca Mode)", padding="10")
        paned_window.add(detail_frame, weight=1)

        self.detail_text = tk.Text(detail_frame, height=5, font=("Segoe UI", 12), wrap="word", padx=10, pady=10, state="disabled", bg="#f4f6f7", bd=0)
        self.detail_text.pack(fill="both", expand=True)

        self.file_path = None

    def setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use('clam')  
        except:
            pass
            
        style.configure("MainTitle.TLabel", font=("Segoe UI", 20, "bold"), foreground="#333")
        style.configure("Header.TLabel", font=("Segoe UI", 10, "bold"), foreground="#555")
        style.configure("StatValue.TLabel", font=("Segoe UI", 14), foreground="#007bff")
        
        style.configure("Custom.Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=10)
        style.configure("Custom.Treeview", font=("Segoe UI", 10), rowheight=30)
        
        style.configure("TButton", font=("Segoe UI", 10), padding=6)
        style.configure("TLabel", font=("Segoe UI", 10))

    def create_stat_label(self, parent, title, value, row, col):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=col, sticky="ew", padx=10)
        
        lbl_title = ttk.Label(frame, text=title, style="Header.TLabel")
        lbl_title.pack(anchor="w")
        
        lbl_val = ttk.Label(frame, text=value, style="StatValue.TLabel")
        lbl_val.pack(anchor="w", pady=(5, 0))
        
        return lbl_val
        
    def on_tree_select(self, event):
        selected_items = self.tree.selection()
        if selected_items:
            item = self.tree.item(selected_items[0])
            values = item['values']
            if values:
                kalimat = values[0]
                bobot = values[1]
                
                self.detail_text.config(state="normal")
                self.detail_text.delete("1.0", "end")
                self.detail_text.insert("1.0", kalimat)
                self.detail_text.config(state="disabled")

    def browse_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("Excel Files", "*.xlsx")])
        if file_path:
            self.file_path = file_path
            self.label_file.config(text=file_path, foreground="#333", font=("Segoe UI", 10))
            self.btn_process.config(state="normal")

    def start_process(self):
        if not self.file_path:
            return
        
        self.btn_process.config(state="disabled", text="⏳ Memproses...")
        self.tree.delete(*self.tree.get_children())
        
        
        threading.Thread(target=self.run_process, daemon=True).start()

    def run_process(self):
        try:
            data, stats = proses_ringkasan_excel(self.file_path)
            self.root.after(0, self.update_ui, data, stats)
        except Exception as e:
            self.root.after(0, self.show_error, str(e))

    def update_ui(self, data, stats):
        
        self.lbl_total_abstrak.config(text=str(stats['total_abstrak']))
        self.lbl_total_kalimat.config(text=str(stats['total_kalimat']))
        self.lbl_total_kata.config(text=str(stats['total_kata']))
        self.lbl_threshold.config(text=f"{stats['threshold']:.4f}")

        
        for i, item in enumerate(data):
            tag = "even" if i % 2 == 0 else "odd"
            self.tree.insert("", "end", values=item, tags=(tag,))

        self.btn_process.config(state="normal", text="⚙️ Mulai Proses")
        messagebox.showinfo("Sukses", "Proses ringkasan selesai!")

    def show_error(self, message):
        self.btn_process.config(state="normal", text="⚙️ Mulai Proses")
        messagebox.showerror("Error", f"Terjadi kesalahan:\n{message}")

if __name__ == "__main__":
    root = tk.Tk()
    app = RingkasanApp(root)
    root.mainloop()
