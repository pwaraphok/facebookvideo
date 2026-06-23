#!/usr/bin/env python3
"""Facebook video downloader — simple GUI using yt-dlp."""

import os
import re
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from yt_dlp import YoutubeDL

HAS_FFMPEG = shutil.which("ffmpeg") is not None

FACEBOOK_URL_PATTERN = re.compile(
    r"https?://(?:[\w-]+\.)?(?:facebook\.com|fb\.watch|fb\.com)/[^\s]+",
    re.IGNORECASE,
)


class FacebookDownloaderApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Facebook Video Downloader")
        self.geometry("640x320")
        self.minsize(520, 280)
        self.resizable(True, True)

        self.output_dir = tk.StringVar(value=os.path.expanduser("~/Downloads"))
        self.url_var = tk.StringVar()
        self.status_var = tk.StringVar(value="วางลิงก์ Facebook แล้วกดดาวน์โหลด")
        self.progress_var = tk.DoubleVar(value=0.0)

        self._downloading = False
        self._build_ui()

    def _build_ui(self) -> None:
        padding = {"padx": 16, "pady": 8}

        header = ttk.Label(
            self,
            text="ดาวน์โหลดวิดีโอ Facebook เป็น MP4",
            font=("Helvetica", 16, "bold"),
        )
        header.pack(anchor="w", **padding)

        url_frame = ttk.Frame(self)
        url_frame.pack(fill="x", **padding)

        ttk.Label(url_frame, text="ลิงก์วิดีโอ:").pack(anchor="w")
        self.url_entry = ttk.Entry(url_frame, textvariable=self.url_var)
        self.url_entry.pack(fill="x", pady=(4, 0))
        self.url_entry.bind("<Return>", lambda _event: self.start_download())

        folder_frame = ttk.Frame(self)
        folder_frame.pack(fill="x", **padding)

        ttk.Label(folder_frame, text="โฟลเดอร์บันทึก:").pack(anchor="w")
        folder_row = ttk.Frame(folder_frame)
        folder_row.pack(fill="x", pady=(4, 0))

        ttk.Entry(folder_row, textvariable=self.output_dir).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(folder_row, text="เลือกโฟลเดอร์", command=self.choose_folder).pack(
            side="left", padx=(8, 0)
        )

        progress_frame = ttk.Frame(self)
        progress_frame.pack(fill="x", **padding)

        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            mode="determinate",
        )
        self.progress_bar.pack(fill="x")

        self.status_label = ttk.Label(
            progress_frame,
            textvariable=self.status_var,
            wraplength=580,
        )
        self.status_label.pack(anchor="w", pady=(6, 0))

        if not HAS_FFMPEG:
            ttk.Label(
                progress_frame,
                text="แนะนำติดตั้ง ffmpeg (brew install ffmpeg) เพื่อรวมวิดีโอ+เสียงเป็น MP4",
                foreground="#b45309",
                wraplength=580,
            ).pack(anchor="w", pady=(4, 0))

        button_frame = ttk.Frame(self)
        button_frame.pack(fill="x", padx=16, pady=(4, 16))

        self.download_btn = ttk.Button(
            button_frame,
            text="ดาวน์โหลด MP4",
            command=self.start_download,
        )
        self.download_btn.pack(side="left")

        ttk.Button(button_frame, text="ล้าง", command=self.clear_form).pack(
            side="left", padx=(8, 0)
        )

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.output_dir.get())
        if folder:
            self.output_dir.set(folder)

    def clear_form(self) -> None:
        if self._downloading:
            return
        self.url_var.set("")
        self.progress_var.set(0.0)
        self.status_var.set("วางลิงก์ Facebook แล้วกดดาวน์โหลด")

    def start_download(self) -> None:
        if self._downloading:
            return

        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("ไม่มีลิงก์", "กรุณาวางลิงก์วิดีโอ Facebook")
            return

        if not FACEBOOK_URL_PATTERN.search(url):
            messagebox.showwarning(
                "ลิงก์ไม่ถูกต้อง",
                "กรุณาใส่ลิงก์ Facebook ที่ถูกต้อง\n"
                "เช่น https://www.facebook.com/.../videos/...",
            )
            return

        output_dir = self.output_dir.get().strip()
        if not output_dir:
            messagebox.showwarning("ไม่มีโฟลเดอร์", "กรุณาเลือกโฟลเดอร์บันทึกไฟล์")
            return

        os.makedirs(output_dir, exist_ok=True)

        self._downloading = True
        self.download_btn.config(state="disabled")
        self.progress_var.set(0.0)
        self.status_var.set("กำลังเตรียมดาวน์โหลด...")

        thread = threading.Thread(
            target=self._download_worker,
            args=(url, output_dir),
            daemon=True,
        )
        thread.start()

    def _download_worker(self, url: str, output_dir: str) -> None:
        output_template = os.path.join(output_dir, "%(title)s [%(id)s].%(ext)s")

        def progress_hook(status: dict) -> None:
            if status.get("status") == "downloading":
                total = status.get("total_bytes") or status.get("total_bytes_estimate")
                downloaded = status.get("downloaded_bytes", 0)
                if total:
                    percent = min(100.0, downloaded / total * 100)
                    self.after(0, self._update_progress, percent, "กำลังดาวน์โหลด...")
                else:
                    self.after(0, self._update_status, "กำลังดาวน์โหลด...")
            elif status.get("status") == "finished":
                filename = status.get("filename", "")
                self.after(0, self._update_progress, 100.0, f"บันทึกแล้ว: {filename}")

        if HAS_FFMPEG:
            fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
        else:
            fmt = "best[ext=mp4]/best"

        ydl_opts = {
            "outtmpl": output_template,
            "format": fmt,
            "merge_output_format": "mp4",
            "progress_hooks": [progress_hook],
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
        }

        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                final_path = ydl.prepare_filename(info)
                if not final_path.endswith(".mp4"):
                    base, _ext = os.path.splitext(final_path)
                    mp4_path = base + ".mp4"
                    if os.path.exists(mp4_path):
                        final_path = mp4_path

            self.after(
                0,
                self._on_success,
                final_path,
            )
        except Exception as exc:
            self.after(0, self._on_error, str(exc))
        finally:
            self.after(0, self._finish_download)

    def _update_progress(self, percent: float, message: str) -> None:
        self.progress_var.set(percent)
        self.status_var.set(message)

    def _update_status(self, message: str) -> None:
        self.status_var.set(message)

    def _on_success(self, filepath: str) -> None:
        self.status_var.set(f"ดาวน์โหลดสำเร็จ: {filepath}")
        messagebox.showinfo("สำเร็จ", f"บันทึกไฟล์แล้ว:\n{filepath}")

    def _on_error(self, error: str) -> None:
        self.progress_var.set(0.0)
        self.status_var.set(f"เกิดข้อผิดพลาด: {error}")
        messagebox.showerror(
            "ดาวน์โหลดไม่สำเร็จ",
            "ไม่สามารถดาวน์โหลดวิดีโอได้\n\n"
            f"{error}\n\n"
            "ตรวจสอบว่าลิงก์เป็นวิดีโอสาธารณะ หรือลองล็อกอิน Facebook ในเบราว์เซอร์",
        )

    def _finish_download(self) -> None:
        self._downloading = False
        self.download_btn.config(state="normal")


def main() -> None:
    app = FacebookDownloaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
