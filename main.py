import os
import re
import sys
import time
import shutil
import tempfile
import threading
import subprocess
import tkinter as tk

from pathlib import Path
from datetime import datetime
from tkinter import ttk, filedialog, messagebox


APP_NAME = "ALIEN RECORDER"


def resource_path(filename):
    """Find a bundled resource or a file beside main.py."""
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    else:
        base = Path(__file__).resolve().parent
    return base / filename


def get_ffmpeg():
    candidates = []

    if getattr(sys, "frozen", False):
        candidates.append(resource_path("ffmpeg.exe"))
        candidates.append(Path(sys.executable).parent / "ffmpeg.exe")

    candidates.append(Path(__file__).resolve().parent / "ffmpeg.exe")

    for path in candidates:
        if path.is_file():
            return str(path)

    return shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")


class AlienRecorder:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("900x760")
        self.root.minsize(650, 620)
        self.root.resizable(True, True)
        self.root.configure(bg="#10131c")

        # Set the same logo on the application window and taskbar.
        self.icon_path = resource_path("alien-recorder.ico")
        if self.icon_path.is_file():
            try:
                self.root.iconbitmap(default=str(self.icon_path))
            except tk.TclError:
                pass

        self.ffmpeg = get_ffmpeg()

        self.recording = False
        self.paused = False
        self.process = None
        self.segment_log = None
        self.temp_dir = None
        self.segments = []
        self.started_at = None
        self.elapsed_before_pause = 0
        self.output_dir = str(Path.home() / "Videos" / "ALIEN-RECORDER")

        self.build_ui()
        self.refresh_devices()
        self.update_timer()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------- UI ----------------

    def build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Alien.TCombobox",
            fieldbackground="#202637",
            background="#202637",
            foreground="white",
            arrowcolor="white"
        )

        header = tk.Frame(self.root, bg="#10131c")
        header.pack(fill="x", padx=20, pady=(15, 8))

        tk.Label(
            header,
            text="ALIEN RECORDER",
            font=("Segoe UI", 23, "bold"),
            fg="#55d6ff",
            bg="#10131c"
        ).pack()

        tk.Label(
            header,
            text="Simple • HD • Smooth Screen Recording",
            font=("Segoe UI", 10),
            fg="#9ba8bd",
            bg="#10131c"
        ).pack(pady=(3, 0))

        button_bar = tk.Frame(self.root, bg="#10131c")
        button_bar.pack(fill="x", padx=20, pady=10)

        self.start_btn = tk.Button(
            button_bar, text="● START",
            command=self.start_recording,
            bg="#13a66b", fg="white",
            activebackground="#0e8958",
            font=("Segoe UI", 11, "bold"),
            relief="flat", padx=18, pady=11
        )
        self.start_btn.pack(side="left", expand=True, fill="x", padx=4)

        self.pause_btn = tk.Button(
            button_bar, text="Ⅱ PAUSE",
            command=self.pause_recording,
            bg="#d99a25", fg="white",
            activebackground="#b77d17",
            font=("Segoe UI", 11, "bold"),
            relief="flat", padx=18, pady=11,
            state="disabled"
        )
        self.pause_btn.pack(side="left", expand=True, fill="x", padx=4)

        self.stop_btn = tk.Button(
            button_bar, text="■ STOP",
            command=self.stop_recording,
            bg="#d94b55", fg="white",
            activebackground="#b83740",
            font=("Segoe UI", 11, "bold"),
            relief="flat", padx=18, pady=11,
            state="disabled"
        )
        self.stop_btn.pack(side="left", expand=True, fill="x", padx=4)

        outer = tk.Frame(self.root, bg="#10131c")
        outer.pack(fill="both", expand=True, padx=20, pady=(5, 12))

        self.canvas = tk.Canvas(
            outer, bg="#10131c",
            highlightthickness=0
        )
        scrollbar = ttk.Scrollbar(
            outer, orient="vertical",
            command=self.canvas.yview
        )
        self.settings_frame = tk.Frame(
            self.canvas, bg="#10131c"
        )

        self.settings_frame.bind(
            "<Configure>",
            lambda event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.settings_frame, anchor="nw"
        )

        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.canvas_window, width=event.width
            )
        )

        self.canvas.bind_all(
            "<MouseWheel>",
            lambda event: self.canvas.yview_scroll(
                int(-1 * (event.delta / 120)), "units"
            )
        )

        self.make_section("RECORDING SETTINGS")

        self.resolution = self.make_option(
            "Resolution",
            ["Original", "1280x720", "1920x1080"],
            "Original"
        )

        self.fps = self.make_option(
            "Frame Rate",
            ["30", "60"],
            "30"
        )

        self.quality = self.make_option(
            "Video Quality",
            ["Balanced", "High", "Ultra High"],
            "High"
        )

        self.make_section("AUDIO SETTINGS")

        self.mic = self.make_option(
            "Microphone",
            ["None"],
            "None"
        )

        self.system_audio = self.make_option(
            "System Audio Input",
            ["None"],
            "None"
        )

        refresh_row = tk.Frame(
            self.settings_frame, bg="#10131c"
        )
        refresh_row.pack(fill="x", pady=(0, 12))

        tk.Button(
            refresh_row,
            text="↻ Detect Audio Devices",
            command=self.refresh_devices,
            bg="#303c55", fg="white",
            activebackground="#405271",
            font=("Segoe UI", 9, "bold"),
            relief="flat", padx=12, pady=8
        ).pack(side="left")

        tk.Label(
            refresh_row,
            text="System audio needs a suitable Windows input device.",
            fg="#9ba8bd", bg="#10131c",
            font=("Segoe UI", 8),
            wraplength=400, justify="left"
        ).pack(side="left", padx=10)

        self.make_section("SAVE LOCATION")

        folder_row = tk.Frame(
            self.settings_frame, bg="#10131c"
        )
        folder_row.pack(fill="x", pady=(0, 15))

        self.folder_label = tk.Label(
            folder_row,
            text=self.output_dir,
            fg="#c8d5e8", bg="#10131c",
            font=("Segoe UI", 9),
            anchor="w", justify="left",
            wraplength=600
        )
        self.folder_label.pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )

        tk.Button(
            folder_row,
            text="Choose Folder",
            command=self.choose_folder,
            bg="#303c55", fg="white",
            activebackground="#405271",
            font=("Segoe UI", 9, "bold"),
            relief="flat", padx=12, pady=8
        ).pack(side="right")

        self.make_section("RECORDING STATUS")

        self.timer_label = tk.Label(
            self.settings_frame,
            text="00:00:00",
            font=("Segoe UI", 30, "bold"),
            fg="#55d6ff", bg="#10131c"
        )
        self.timer_label.pack(pady=(2, 8))

        self.status_label = tk.Label(
            self.settings_frame,
            text="Ready to record",
            font=("Segoe UI", 10),
            fg="#9ba8bd", bg="#10131c"
        )
        self.status_label.pack(pady=(0, 15))

        self.make_section("IMPORTANT NOTES")

        notes = (
            "• Recordings are saved as MP4 files.\n"
            "• Pause and Resume create separate recording segments "
            "that are joined when you press STOP.\n"
            "• System audio is not automatically available on every PC. "
            "A suitable input device, such as Stereo Mix, may be needed.\n"
            "• Recording time is limited by available disk space."
        )

        tk.Label(
            self.settings_frame,
            text=notes,
            fg="#9ba8bd", bg="#10131c",
            font=("Segoe UI", 9),
            justify="left",
            wraplength=700,
            anchor="w"
        ).pack(fill="x", pady=(0, 20))

    def make_section(self, title):
        tk.Label(
            self.settings_frame,
            text=title,
            font=("Segoe UI", 10, "bold"),
            fg="#55d6ff",
            bg="#10131c",
            anchor="w"
        ).pack(fill="x", pady=(12, 8))

        tk.Frame(
            self.settings_frame,
            bg="#303c55",
            height=1
        ).pack(fill="x", pady=(0, 10))

    def make_option(self, label, values, default):
        row = tk.Frame(self.settings_frame, bg="#10131c")
        row.pack(fill="x", pady=5)

        tk.Label(
            row,
            text=label,
            fg="#dce5f3",
            bg="#10131c",
            font=("Segoe UI", 10),
            width=22,
            anchor="w"
        ).pack(side="left")

        variable = tk.StringVar(value=default)

        combo = ttk.Combobox(
            row,
            textvariable=variable,
            values=values,
            state="readonly",
            style="Alien.TCombobox",
            width=32
        )
        combo.pack(side="left", fill="x", expand=True)

        return variable

    # ---------------- Audio devices ----------------

    def refresh_devices(self):
        if not self.ffmpeg:
            self.mic.set("None")
            self.system_audio.set("None")
            self.status_label.config(
                text="FFmpeg will be bundled in the GitHub EXE build."
            )
            return

        try:
            result = subprocess.run(
                [
                    self.ffmpeg,
                    "-hide_banner",
                    "-list_devices", "true",
                    "-f", "dshow",
                    "-i", "dummy"
                ],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                )
            )

            output = (result.stderr or "") + (result.stdout or "")
            devices = []

            for line in output.splitlines():
                match = re.search(
                    r'"(.+?)"\s+\(audio\)',
                    line,
                    re.IGNORECASE
                )
                if match:
                    name = match.group(1)
                    if name not in devices:
                        devices.append(name)

            values = ["None"] + devices

            old_mic = self.mic.get()
            old_system = self.system_audio.get()

            self.set_combo_values(self.mic, values)
            self.set_combo_values(self.system_audio, values)

            self.mic.set(old_mic if old_mic in values else "None")
            self.system_audio.set(
                old_system if old_system in values else "None"
            )

            self.status_label.config(
                text=f"Found {len(devices)} audio input device(s)."
            )

        except Exception as error:
            self.status_label.config(
                text=f"Could not detect audio devices: {error}"
            )

    def set_combo_values(self, variable, values):
        for widget in self.settings_frame.winfo_children():
            for child in widget.winfo_children():
                if isinstance(child, ttk.Combobox):
                    if child.cget("textvariable") == str(variable):
                        child["values"] = values

    # ---------------- Folder ----------------

    def choose_folder(self):
        folder = filedialog.askdirectory(
            title="Choose recording folder",
            initialdir=self.output_dir
        )
        if folder:
            self.output_dir = folder
            self.folder_label.config(text=folder)

    # ---------------- FFmpeg command ----------------

    def make_command(self, output):
        fps = self.fps.get()
        resolution = self.resolution.get()
        quality = self.quality.get()

        crf = {
            "Ultra High": "17",
            "High": "20",
            "Balanced": "25"
        }.get(quality, "20")

        command = [
            self.ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel", "error",
            "-f", "gdigrab",
            "-framerate", fps,
            "-draw_mouse", "1",
            "-i", "desktop"
        ]

        selected_devices = []

        mic_name = self.mic.get().strip()
        system_name = self.system_audio.get().strip()

        if mic_name and mic_name != "None":
            selected_devices.append(mic_name)

        if (
            system_name and system_name != "None"
            and system_name not in selected_devices
        ):
            selected_devices.append(system_name)

        for device in selected_devices:
            command += [
                "-f", "dshow",
                "-i", "audio=" + device
            ]

        command += ["-map", "0:v:0"]

        if len(selected_devices) == 1:
            command += ["-map", "1:a:0"]

        elif len(selected_devices) == 2:
            command += [
                "-filter_complex",
                "[1:a:0][2:a:0]amix=inputs=2:duration=longest[aout]",
                "-map", "[aout]"
            ]

        else:
            command += ["-an"]

        if resolution != "Original":
            width, height = resolution.split("x")
            command += [
                "-vf",
                (
                    f"scale={width}:{height}:"
                    "force_original_aspect_ratio=decrease,"
                    f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
                )
            ]

        command += [
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", crf,
            "-pix_fmt", "yuv420p"
        ]

        if selected_devices:
            command += [
                "-c:a", "aac",
                "-b:a", "160k"
            ]

        command += [
            "-f", "matroska",
            output
        ]

        return command

    # ---------------- Recording ----------------

    def start_recording(self):
        if self.recording:
            return

        if not self.ffmpeg:
            messagebox.showerror(
                "FFmpeg not found",
                "FFmpeg was not found.\n\n"
                "If you are testing the Python source directly, "
                "you need FFmpeg available on your PC.\n"
                "The GitHub Actions build downloads and bundles it "
                "inside the EXE automatically."
            )
            return

        try:
            os.makedirs(self.output_dir, exist_ok=True)

            self.temp_dir = tempfile.mkdtemp(
                prefix="alien_recorder_",
                dir=self.output_dir
            )

            self.segments = []
            self.elapsed_before_pause = 0
            self.started_at = time.time()

            if not self.start_segment():
                self.cleanup_temp()
                return

            self.recording = True
            self.paused = False

            self.start_btn.config(state="disabled")
            self.pause_btn.config(state="normal", text="Ⅱ PAUSE")
            self.stop_btn.config(state="normal")

            self.status_label.config(text="Recording...")

        except Exception as error:
            self.cleanup_temp()
            messagebox.showerror("Start error", str(error))

    def start_segment(self):
        segment_path = os.path.join(
            self.temp_dir,
            f"segment_{len(self.segments) + 1:04d}.mkv"
        )

        log_path = os.path.join(
            self.temp_dir,
            f"segment_{len(self.segments) + 1:04d}.log"
        )

        self.segment_log = open(
            log_path, "w", encoding="utf-8", errors="replace"
        )

        command = self.make_command(segment_path)

        try:
            self.process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=self.segment_log,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                )
            )

            self.current_segment = segment_path
            self.root.after(1200, self.check_process)
            return True

        except Exception as error:
            self.segment_log.close()
            self.segment_log = None
            self.process = None

            messagebox.showerror(
                "FFmpeg Error",
                f"Could not start FFmpeg:\n{error}"
            )
            return False

    def check_process(self):
        if not self.recording or self.paused:
            return

        if self.process and self.process.poll() is not None:
            error_text = self.read_current_log()

            self.recording = False
            self.paused = False
            self.process = None

            self.start_btn.config(state="normal")
            self.pause_btn.config(state="disabled")
            self.stop_btn.config(state="disabled")

            self.status_label.config(
                text="Recording stopped due to an error."
            )

            messagebox.showerror(
                "Recording Error",
                error_text or "FFmpeg stopped unexpectedly."
            )
            return

        self.root.after(1200, self.check_process)

    def read_current_log(self):
        if self.segment_log:
            try:
                self.segment_log.flush()
                path = self.segment_log.name
                self.segment_log.close()
                self.segment_log = None

                with open(
                    path, "r", encoding="utf-8", errors="replace"
                ) as file:
                    return file.read()[-5000:]
            except Exception:
                pass

        return ""

    def finish_segment(self):
        if not self.process:
            return True

        process = self.process

        try:
            if process.poll() is None:
                process.stdin.write(b"q\n")
                process.stdin.flush()
                process.wait(timeout=25)

        except Exception:
            try:
                process.terminate()
                process.wait(timeout=8)
            except Exception:
                try:
                    process.kill()
                except Exception:
                    pass

        self.process = None

        if self.segment_log:
            self.segment_log.flush()
            self.segment_log.close()
            self.segment_log = None

        if (
            hasattr(self, "current_segment")
            and os.path.isfile(self.current_segment)
            and os.path.getsize(self.current_segment) > 0
        ):
            self.segments.append(self.current_segment)
            return True

        return False

    def pause_recording(self):
        if not self.recording:
            return

        if not self.paused:
            if self.started_at:
                self.elapsed_before_pause += time.time() - self.started_at

            self.finish_segment()
            self.paused = True

            self.pause_btn.config(text="▶ RESUME")
            self.status_label.config(text="Paused")

        else:
            if not self.start_segment():
                self.recording = False
                self.paused = False
                self.start_btn.config(state="normal")
                self.pause_btn.config(state="disabled")
                self.stop_btn.config(state="disabled")
                self.status_label.config(text="Could not resume.")
                return

            self.started_at = time.time()
            self.paused = False

            self.pause_btn.config(text="Ⅱ PAUSE")
            self.status_label.config(text="Recording...")

    def stop_recording(self):
        if not self.recording:
            return

        self.recording = False

        if not self.paused:
            if self.started_at:
                self.elapsed_before_pause += time.time() - self.started_at

            self.finish_segment()

        self.paused = False

        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled", text="Ⅱ PAUSE")
        self.stop_btn.config(state="disabled")

        self.status_label.config(text="Preparing MP4...")

        if not self.segments:
            self.cleanup_temp()
            self.status_label.config(text="No recording was saved.")
            messagebox.showerror(
                "Recording Error",
                "No valid recording segment was created."
            )
            return

        threading.Thread(
            target=self.export_recording,
            daemon=True
        ).start()

    # ---------------- Export ----------------

    def export_recording(self):
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_path = os.path.join(
            self.output_dir,
            f"ALIEN-RECORDER_{timestamp}.mp4"
        )

        try:
            if len(self.segments) == 1:
                command = [
                    self.ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel", "error",
                    "-i", self.segments[0],
                    "-c", "copy",
                    "-movflags", "+faststart",
                    output_path
                ]

            else:
                list_path = os.path.join(
                    self.temp_dir, "concat_list.txt"
                )

                with open(
                    list_path, "w", encoding="utf-8"
                ) as file:
                    for segment in self.segments:
                        safe_path = (
                            os.path.abspath(segment)
                            .replace("\\", "/")
                            .replace("'", r"'\''")
                        )
                        file.write(f"file '{safe_path}'\n")

                command = [
                    self.ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel", "error",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", list_path,
                    "-c", "copy",
                    "-movflags", "+faststart",
                    output_path
                ]

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=600,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                )
            )

            if result.returncode != 0:
                raise RuntimeError(
                    result.stderr or "MP4 export failed."
                )

            self.cleanup_temp()

            self.root.after(
                0,
                lambda: self.export_finished(output_path)
            )

        except Exception as error:
            self.root.after(
                0,
                lambda message=str(error): self.export_failed(message)
            )

    def export_finished(self, output_path):
        self.status_label.config(text="Recording saved successfully.")

        messagebox.showinfo(
            "Recording Complete",
            f"Your video has been saved:\n\n{output_path}"
        )

    def export_failed(self, error):
        self.status_label.config(text="Export failed.")

        messagebox.showerror(
            "Export Error",
            "Could not create the MP4 file.\n\n"
            f"{error}\n\n"
            f"Temporary files are kept here:\n{self.temp_dir}"
        )

    def cleanup_temp(self):
        if self.temp_dir and os.path.isdir(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir)
            except Exception:
                pass

        self.temp_dir = None

    # ---------------- Timer ----------------

    def update_timer(self):
        if self.recording:
            elapsed = self.elapsed_before_pause

            if not self.paused and self.started_at:
                elapsed += time.time() - self.started_at

            seconds = int(elapsed)
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            secs = seconds % 60

            self.timer_label.config(
                text=f"{hours:02d}:{minutes:02d}:{secs:02d}"
            )

        else:
            self.timer_label.config(text="00:00:00")

        self.root.after(500, self.update_timer)

    # ---------------- Close ----------------

    def on_close(self):
        if self.recording:
            answer = messagebox.askyesno(
                "Exit",
                "Recording is active. Stop and exit?"
            )

            if not answer:
                return

            self.stop_recording()
            self.root.after(500, self.root.destroy)
        else:
            self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = AlienRecorder(window)
    window.mainloop()
