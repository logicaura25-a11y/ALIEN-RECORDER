
import os
import sys
import time
import shutil
import tempfile
import subprocess
import tkinter as tk

from tkinter import ttk, filedialog, messagebox
from datetime import datetime


APP_NAME = "ALIEN RECORDER"


def get_ffmpeg():
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))

    local = os.path.join(base, "ffmpeg.exe")

    if os.path.isfile(local):
        return local

    return shutil.which("ffmpeg")


class AlienRecorder:

    def __init__(self, root):

        self.root = root
        self.root.title("ALIEN RECORDER V1.1")
        self.root.geometry("650x650")
        self.root.configure(bg="#101522")
        self.root.resizable(False, False)

        self.process = None
        self.ffmpeg = None
        self.log_file = None

        self.folder = os.path.join(
            os.path.expanduser("~"), "Videos"
        )

        self.temp_folder = None
        self.segments = []

        self.elapsed = 0
        self.started_at = None
        self.state = "idle"

        self.create_ui()

        self.root.after(500, self.tick)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def label(self, parent, text, size=11, color="#dce7f7"):

        return tk.Label(
            parent,
            text=text,
            font=("Segoe UI", size),
            fg=color,
            bg=parent["bg"]
        )

    def create_ui(self):

        self.label(
            self.root, APP_NAME, 27, "#55d6ff"
        ).pack(pady=(22, 2))

        self.label(
            self.root,
            "HD SCREEN RECORDING STUDIO",
            10,
            "#8496b3"
        ).pack()

        panel = tk.Frame(
            self.root,
            bg="#1b2638",
            padx=22,
            pady=18
        )

        panel.pack(fill="x", padx=25, pady=22)

        self.status = self.label(
            panel, "● READY", 12, "#39df9b"
        )

        self.status.grid(
            row=0, column=0, columnspan=2, pady=8
        )

        settings = [
            ("Resolution", ["Original", "1920x1080", "1280x720"]),
            ("Frame Rate", ["30", "60"]),
            ("Quality", ["High", "Balanced", "Ultra High"])
        ]

        self.controls = {}

        for i, (name, values) in enumerate(settings, start=1):

            self.label(
                panel, name
            ).grid(row=i, column=0, sticky="w", pady=9)

            combo = ttk.Combobox(
                panel,
                values=values,
                state="readonly",
                width=20
            )

            combo.set(values[0])

            combo.grid(
                row=i, column=1, sticky="e", padx=15
            )

            self.controls[name] = combo

        self.label(
            panel, "Microphone device (optional)"
        ).grid(row=4, column=0, sticky="w", pady=9)

        self.mic = ttk.Entry(panel, width=25)
        self.mic.grid(row=4, column=1, padx=15)

        self.label(
            panel, "System audio device (optional)"
        ).grid(row=5, column=0, sticky="w", pady=9)

        self.system_audio = ttk.Entry(panel, width=25)
        self.system_audio.grid(row=5, column=1, padx=15)

        tk.Button(
            panel,
            text="LIST AUDIO DEVICES",
            command=self.list_devices,
            bg="#344966",
            fg="white",
            relief="flat",
            padx=12
        ).grid(
            row=6, column=0, columnspan=2, pady=12
        )

        folder_frame = tk.Frame(
            self.root, bg="#101522"
        )

        folder_frame.pack(fill="x", padx=30)

        self.folder_text = self.label(
            folder_frame,
            "Save: " + self.folder,
            9,
            "#aab6cc"
        )

        self.folder_text.pack(
            side="left", fill="x", expand=True
        )

        tk.Button(
            folder_frame,
            text="Browse",
            command=self.choose_folder,
            bg="#273750",
            fg="white",
            relief="flat"
        ).pack(side="right")

        self.timer = self.label(
            self.root, "00:00:00", 32, "#55d6ff"
        )

        self.timer.pack(pady=20)

        buttons = tk.Frame(
            self.root, bg="#101522"
        )

        buttons.pack(pady=8)

        self.start_btn = tk.Button(
            buttons,
            text="● START",
            command=self.start,
            bg="#e53955",
            fg="white",
            font=("Segoe UI", 12, "bold"),
            width=12,
            pady=12,
            relief="flat"
        )

        self.start_btn.grid(row=0, column=0, padx=5)

        self.pause_btn = tk.Button(
            buttons,
            text="Ⅱ PAUSE",
            command=self.pause,
            bg="#e6a23c",
            fg="black",
            font=("Segoe UI", 11, "bold"),
            width=12,
            pady=12,
            relief="flat",
            state="disabled"
        )

        self.pause_btn.grid(row=0, column=1, padx=5)

        self.stop_btn = tk.Button(
            buttons,
            text="■ STOP",
            command=self.stop,
            bg="#344966",
            fg="white",
            font=("Segoe UI", 12, "bold"),
            width=12,
            pady=12,
            relief="flat",
            state="disabled"
        )

        self.stop_btn.grid(row=0, column=2, padx=5)

        self.label(
            self.root,
            "Unlimited duration | Limited by available disk space",
            9,
            "#8496b3"
        ).pack(pady=15)

        self.label(
            self.root,
            "ALIEN TECHNOLOGY | VERSION 1.1",
            9,
            "#65738b"
        ).pack(side="bottom", pady=12)

    def choose_folder(self):

        folder = filedialog.askdirectory()

        if folder:
            self.folder = folder

            self.folder_text.config(
                text="Save: " + folder
            )

    def list_devices(self):

        ffmpeg = get_ffmpeg()

        if not ffmpeg:
            messagebox.showerror(
                "FFmpeg Missing",
                "FFmpeg executable not found."
            )
            return

        try:
            result = subprocess.run(
                [
                    ffmpeg,
                    "-list_devices", "true",
                    "-f", "dshow",
                    "-i", "dummy"
                ],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                )
            )

            messagebox.showinfo(
                "Audio Devices",
                result.stderr[-6000:] or "No device found."
            )

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def make_command(self, output):

        fps = self.controls["Frame Rate"].get()
        resolution = self.controls["Resolution"].get()
        quality = self.controls["Quality"].get()

        crf = {
            "High": "20",
            "Balanced": "25",
            "Ultra High": "17"
        }[quality]

        cmd = [
            self.ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel", "warning",
            "-thread_queue_size", "1024",
            "-f", "gdigrab",
            "-framerate", fps,
            "-draw_mouse", "1",
            "-i", "desktop"
        ]

        devices = [
            self.mic.get().strip(),
            self.system_audio.get().strip()
        ]

        devices = [d for d in devices if d]

        for device in devices:

            cmd += [
                "-thread_queue_size", "1024",
                "-f", "dshow",
                "-i", "audio=" + device
            ]

        cmd += ["-map", "0:v:0"]

        if len(devices) == 1:
            cmd += ["-map", "1:a:0"]

        elif len(devices) == 2:

            cmd += [
                "-filter_complex",
                "[1:a:0][2:a:0]amix=inputs=2:duration=longest[aout]",
                "-map", "[aout]"
            ]

        else:
            cmd += ["-an"]

        if resolution != "Original":

            width, height = resolution.split("x")

            cmd += [
                "-vf",
                f"scale={width}:{height}:flags=lanczos"
            ]

        cmd += [
            "-r", fps,
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", crf,
            "-pix_fmt", "yuv420p"
        ]

        if devices:
            cmd += [
                "-c:a", "aac",
                "-b:a", "160k"
            ]

        cmd += [
            "-f", "matroska",
            output
        ]

        return cmd

    def begin_segment(self):

        filename = (
            f"segment_{len(self.segments):04d}.mkv"
        )

        path = os.path.join(
            self.temp_folder, filename
        )

        self.log_file = tempfile.TemporaryFile(
            mode="w+b"
        )

        try:

            command = self.make_command(path)

            self.process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=self.log_file,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                )
            )

            time.sleep(1)

            if self.process.poll() is not None:

                self.log_file.seek(0)

                error = self.log_file.read().decode(
                    "utf-8", errors="replace"
                )

                self.process = None
                self.log_file.close()
                self.log_file = None

                raise RuntimeError(
                    "FFmpeg failed to start:\n\n" +
                    error[-4000:]
                )

            self.segments.append(path)

            return True

        except Exception as e:

            if self.log_file:
                self.log_file.close()
                self.log_file = None

            self.process = None

            messagebox.showerror(
                "FFmpeg Error",
                str(e)
            )

            return False

    def finish_segment(self):

        if not self.process:
            return

        process = self.process
        self.process = None

        try:

            process.stdin.write(b"q\n")
            process.stdin.flush()
            process.wait(timeout=30)

        except subprocess.TimeoutExpired:

            process.kill()
            process.wait()

        except Exception:

            if process.poll() is None:
                process.kill()
                process.wait()

        if self.log_file:
            self.log_file.close()
            self.log_file = None

    def start(self):

        self.ffmpeg = get_ffmpeg()

        if not self.ffmpeg:

            messagebox.showerror(
                "FFmpeg Missing",
                "FFmpeg not found.\n"
                "Install FFmpeg or use the bundled EXE."
            )

            return

        try:

            os.makedirs(
                self.folder, exist_ok=True
            )

            self.temp_folder = os.path.join(
                self.folder,
                "_alien_temp_" +
                datetime.now().strftime("%Y%m%d_%H%M%S")
            )

            os.makedirs(self.temp_folder)

            self.segments = []
            self.elapsed = 0

            if not self.begin_segment():

                self.cleanup()
                return

            self.started_at = time.time()
            self.state = "recording"

            self.status.config(
                text="● RECORDING",
                fg="#ff405b"
            )

            self.start_btn.config(state="disabled")
            self.pause_btn.config(state="normal")
            self.stop_btn.config(state="normal")

        except Exception as e:

            messagebox.showerror(
                "Start Error", str(e)
            )

    def pause(self):

        if self.state == "recording":

            self.elapsed += (
                time.time() - self.started_at
            )

            self.finish_segment()

            self.state = "paused"

            self.status.config(
                text="Ⅱ PAUSED",
                fg="#e6a23c"
            )

            self.pause_btn.config(
                text="▶ RESUME"
            )

        elif self.state == "paused":

            if self.begin_segment():

                self.started_at = time.time()
                self.state = "recording"

                self.status.config(
                    text="● RECORDING",
                    fg="#ff405b"
                )

                self.pause_btn.config(
                    text="Ⅱ PAUSE"
                )

    def stop(self):

        if self.state not in ("recording", "paused"):
            return

        if self.state == "recording":

            self.elapsed += (
                time.time() - self.started_at
            )

        self.finish_segment()

        self.state = "processing"

        self.status.config(
            text="PROCESSING VIDEO...",
            fg="#55d6ff"
        )

        self.pause_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")

        self.root.update_idletasks()

        output = os.path.join(
            self.folder,
            "ALIEN_" +
            datetime.now().strftime("%Y%m%d_%H%M%S") +
            ".mp4"
        )

        try:

            if not self.segments:
                raise RuntimeError("No video segments found.")

            if len(self.segments) == 1:

                cmd = [
                    self.ffmpeg,
                    "-y",
                    "-i", self.segments[0],
                    "-c", "copy",
                    "-movflags", "+faststart",
                    output
                ]

            else:

                list_file = os.path.join(
                    self.temp_folder, "concat.txt"
                )

                with open(
                    list_file, "w", encoding="utf-8"
                ) as f:

                    for segment in self.segments:

                        safe_path = os.path.abspath(
                            segment
                        ).replace("\\", "/")

                        safe_path = safe_path.replace(
                            "'", "'\\''"
                        )

                        f.write(
                            "file '" + safe_path + "'\n"
                        )

                cmd = [
                    self.ffmpeg,
                    "-y",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", list_file,
                    "-c", "copy",
                    "-movflags", "+faststart",
                    output
                ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )

            if result.returncode != 0:

                raise RuntimeError(
                    result.stderr[-4000:]
                )

            self.status.config(
                text="● RECORDING SAVED",
                fg="#39df9b"
            )

            messagebox.showinfo(
                "Success",
                "Video saved successfully!\n\n" + output
            )

        except Exception as e:

            self.status.config(
                text="● EXPORT FAILED",
                fg="#ff405b"
            )

            messagebox.showerror(
                "Export Error",
                str(e)
            )

            self.temp_folder = None

        self.state = "idle"

        self.start_btn.config(state="normal")
        self.pause_btn.config(
            state="disabled", text="Ⅱ PAUSE"
        )
        self.stop_btn.config(state="disabled")

        self.elapsed = 0
        self.started_at = None

        self.timer.config(text="00:00:00")

        self.cleanup()

    def cleanup(self):

        if self.temp_folder and os.path.isdir(
            self.temp_folder
        ):

            shutil.rmtree(
                self.temp_folder,
                ignore_errors=True
            )

        self.temp_folder = None

    def tick(self):

        if self.state == "recording":

            if self.process and self.process.poll() is not None:

                self.process = None
                self.started_at = None
                self.state = "failed"

                if self.log_file:
                    self.log_file.close()
                    self.log_file = None

                self.status.config(
                    text="● RECORDING ERROR",
                    fg="#ff405b"
                )

                self.start_btn.config(state="normal")
                self.pause_btn.config(state="disabled")
                self.stop_btn.config(state="disabled")

                messagebox.showerror(
                    "Recording Error",
                    "FFmpeg stopped unexpectedly. "
                    "Temporary video files are preserved."
                )

            else:

                elapsed = int(
                    self.elapsed +
                    time.time() - self.started_at
                )

                self.show_time(elapsed)

        elif self.state == "paused":

            self.show_time(int(self.elapsed))

        self.root.after(500, self.tick)

    def show_time(self, seconds):

        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60

        self.timer.config(
            text=f"{h:02}:{m:02}:{s:02}"
        )

    def on_close(self):

        if self.state in ("recording", "paused"):

            if not messagebox.askyesno(
                "Exit",
                "Stop recording and close application?"
            ):
                return

            self.stop()

        if self.process:
            self.finish_segment()

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()
    app = AlienRecorder(root)
    root.mainloop()
