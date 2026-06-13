import tkinter as tk
from tkinter import ttk, messagebox
import csv
import subprocess
import time
import generator
import external_sort
import threading
import os

tree = None

def clear_table():
    for item in tree.get_children():
        tree.delete(item)

def load_file(filename):
    clear_table()
    try:
        mode = "rb" if filename.endswith(".bin") else "r"
        with open(filename, mode) as f:
            if filename.endswith(".bin"):
                content = f.read().decode("utf-8").splitlines()
                reader = csv.reader(content)
            else:
                reader = csv.reader(f)
            headers = next(reader)
            tree["columns"] = headers
            tree["show"] = "headings"
            for col in headers:
                tree.heading(col, text=col)
                tree.column(col, width=140)
            for i, row in enumerate(reader):
                tree.insert("", "end", values=row)
                if i >= 1000:
                    break
    except Exception as e:
        messagebox.showerror("Ошибка", str(e))

def generate():
    def task():
        set_status("Генерация...")
        start = time.time()
        if file_type.get() == "csv":
            generator.generate_csv("films.csv")
            load_file("films.csv")
        else:
            generator.generate_bin("films.bin")
            load_file("films.bin")
        end = time.time()
        set_status(f"Готово | генерация {round(end - start, 2)} сек")
    threading.Thread(target=task).start()

def show(file):
    load_file(file)

def sort_python():
    def task():
        set_status("Сортировка Python...")
        if file_type.get() == "csv":
            stats = external_sort.external_sort("films.csv", "sorted_py.txt", combo.get(), chunk_mb=80)
        else:
            stats = external_sort.external_sort("films.bin", "sorted_py.txt", combo.get(), chunk_mb=80)
        show("sorted_py.txt")
        set_status(f"split: {round(stats['split'],2)}s | merge: {round(stats['merge'],2)}s | total: {round(stats['total'],2)}s")
    threading.Thread(target=task).start()

def sort_cpp():
    def task():
        cpp_binary = "./cpp_sort"
        if not os.path.exists(cpp_binary):
            set_status("Ошибка: cpp_sort не найден. Скомпилируйте C++ код.")
            messagebox.showerror(
                "Ошибка",
                "cpp_sort не найден.\n\nСкомпилируйте командой:\ng++ -O2 -o cpp_sort cpp_sort.cpp"
            )
            return
        set_status("C++ сортировка...")
        start = time.time()
        key = combo.get()
        cmd = [cpp_binary, "--key", key, "--chunk-mb", "80", "--in", "films.csv", "--out", "sorted_cpp.txt"]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            end = time.time()
            show("sorted_cpp.txt")
            output = result.stdout.strip().splitlines()
            split_str = merge_str = total_str = ""
            for line in output:
                if line.startswith("split:"):
                    split_str = line.split(":")[1].strip()
                elif line.startswith("merge:"):
                    merge_str = line.split(":")[1].strip()
                elif line.startswith("total:"):
                    total_str = line.split(":")[1].strip()
            if split_str:
                set_status(f"C++ split: {split_str} merge: {merge_str} total: {total_str}")
            else:
                set_status(f"C++ готово за {round(end - start, 2)} сек")
            if result.returncode != 0 and result.stderr:
                messagebox.showerror("Ошибка C++", result.stderr[:500])
        except subprocess.TimeoutExpired:
            set_status("C++ сортировка превысила 10 минут")
            messagebox.showerror("Ошибка", "Сортировка C++ заняла слишком много времени")
        except Exception as e:
            set_status(f"Ошибка C++: {e}")
            messagebox.showerror("Ошибка", str(e))
    threading.Thread(target=task).start()

window = tk.Tk()
window.title("Внешняя сортировка фильмов (ЛР 5.1)")
window.geometry("1200x700")

tk.Label(window, text="Ключ сортировки").pack()
combo = ttk.Combobox(window, values=[
    "film_id", "title", "studio", "genre",
    "release_year", "cost", "revenue", "critic_score", "audience_score"
], width=30)
combo.current(0)
combo.pack(pady=5)

tk.Label(window, text="Тип файла").pack()
file_type = ttk.Combobox(window, values=["csv", "bin"], width=10)
file_type.current(0)
file_type.pack(pady=5)

tk.Button(window, text="Сгенерировать (>1 ГБ)", command=generate, width=30).pack(pady=3)
tk.Button(window, text="Python sort", command=sort_python).pack()
tk.Button(window, text="C++ sort", command=sort_cpp).pack()

frame = tk.Frame(window)
frame.pack(fill="both", expand=True)

scroll_x = tk.Scrollbar(frame, orient="horizontal")
scroll_y = tk.Scrollbar(frame)
tree = ttk.Treeview(frame, yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
scroll_y.config(command=tree.yview)
scroll_x.config(command=tree.xview)
scroll_y.pack(side="right", fill="y")
scroll_x.pack(side="bottom", fill="x")
tree.pack(fill="both", expand=True)

status = tk.Label(window, text="Готово", bd=1, relief=tk.SUNKEN, anchor="w")
status.pack(side="bottom", fill="x")

def set_status(text):
    window.after(0, lambda: status.config(text=text))

window.mainloop()