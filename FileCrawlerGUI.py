#!/usr/bin/env python
# File Name: FileCrawlerGUI.py
# Description: Simple desktop GUI for FileCrawler searches.

import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import FileCrawler as crawler


class FileCrawlerGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FileCrawler")
        self.geometry("640x320")
        self.resizable(False, False)

        self.directory_var = tk.StringVar()
        self.keywords_var = tk.StringVar()
        self.output_var = tk.StringVar(value=crawler.OUTPUT_FILE)
        self.status_var = tk.StringVar(value="Ready")

        self._build_ui()

    def _build_ui(self):
        padding = {"padx": 12, "pady": 6}

        title = ttk.Label(self, text="FileCrawler Search", font=("Helvetica", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, **padding)

        ttk.Label(self, text="Directory").grid(row=1, column=0, sticky="w", **padding)
        dir_entry = ttk.Entry(self, textvariable=self.directory_var, width=50)
        dir_entry.grid(row=1, column=1, sticky="we", **padding)
        ttk.Button(self, text="Browse...", command=self._browse_directory).grid(
            row=1, column=2, **padding
        )

        ttk.Label(self, text="Keywords (-- separated)").grid(
            row=2, column=0, sticky="w", **padding
        )
        keywords_entry = ttk.Entry(self, textvariable=self.keywords_var, width=50)
        keywords_entry.grid(row=2, column=1, sticky="we", **padding)

        ttk.Label(self, text="Output file").grid(row=3, column=0, sticky="w", **padding)
        output_entry = ttk.Entry(self, textvariable=self.output_var, width=50)
        output_entry.grid(row=3, column=1, sticky="we", **padding)
        ttk.Button(self, text="Browse...", command=self._browse_output).grid(
            row=3, column=2, **padding
        )

        self.run_button = ttk.Button(self, text="Run Search", command=self._run_search)
        self.run_button.grid(row=4, column=0, columnspan=3, **padding)

        status = ttk.Label(self, textvariable=self.status_var)
        status.grid(row=5, column=0, columnspan=3, **padding)

        self.columnconfigure(1, weight=1)

    def _browse_directory(self):
        directory = filedialog.askdirectory()
        if directory:
            self.directory_var.set(directory)

    def _browse_output(self):
        output = filedialog.asksaveasfilename(
            title="Select output file",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if output:
            self.output_var.set(output)

    def _run_search(self):
        directory = self.directory_var.get().strip()
        keywords_raw = self.keywords_var.get().strip()
        output_file = self.output_var.get().strip() or crawler.OUTPUT_FILE

        if not directory:
            messagebox.showerror("Missing directory", "Please choose a directory.")
            return
        if not keywords_raw:
            messagebox.showerror("Missing keywords", "Please enter at least one keyword.")
            return

        keywords = [k.strip() for k in keywords_raw.split("--") if k.strip()]
        unique_keywords = list(dict.fromkeys(keywords))

        self.run_button.configure(state="disabled")
        self.status_var.set("Searching...")

        def task():
            ok = crawler.run_search(directory, unique_keywords, output_file)

            def done():
                self.run_button.configure(state="normal")
                if ok:
                    self.status_var.set(f"Done. Results saved to {output_file}")
                else:
                    self.status_var.set("Search failed. See console for details.")

            self.after(0, done)

        threading.Thread(target=task, daemon=True).start()


if __name__ == "__main__":
    app = FileCrawlerGUI()
    app.mainloop()
