# app.py — BornCode video compressor (GUI + CLI) targeting ~9MB
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import font as tkfont
import subprocess, os, re, shlex, sys, time, shutil

TARGET_FILESIZE_MB = 8.2
AUDIO_BITRATE_KBPS = 128
MIN_VIDEO_BITRATE_KBPS = 64
MAX_WARN_DURATION_SECONDS = 300  # 5 minutes: ask before compressing a long video
COPY_MAX_BYTES = int(9.5 * 1024 * 1024)  # already under Discord's 10 MB limit: copy instead of encode

_ENCODER_CACHE = {}

# BornCode — soft glass, blue and white (see DESIGN.md)
BRAND_BLUE = "#2D4799"
BRAND_BLUE_LIGHT = "#4067BA"
BRAND_SKY = "#6FA3E0"
BRAND_SURFACE = "#F5F8FC"
BRAND_SURFACE_2 = "#D9E2EE"
BRAND_INK = "#16213E"
BRAND_MUTED = "#3B4C86"
BRAND_WHITE = "#FFFFFF"
BRAND_TITLE = "BornCode Video Compressor (~9MB)"

def resource_path(*parts):
    # Resolve assets both from source and from a PyInstaller onefile bundle (_MEIPASS)
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)

def ui_font(size=10, weight="normal"):
    for family in ("Noto Sans Thai", "Leelawadee UI", "Segoe UI", "Arial"):
        if family in tkfont.families():
            return (family, size, weight)
    return ("TkDefaultFont", size, weight)

def apply_brand_icon(window):
    try:
        window.iconbitmap(resource_path("assets", "brand", "borncode-video.ico"))
    except Exception:
        pass

def brand_button(parent, text, command, primary=False):
    if primary:
        return tk.Button(parent, text=text, command=command, font=ui_font(11, "bold"),
                         bg=BRAND_BLUE, fg=BRAND_WHITE, activebackground=BRAND_BLUE_LIGHT,
                         activeforeground=BRAND_WHITE, relief="flat", bd=0,
                         padx=18, pady=10, cursor="hand2")
    return tk.Button(parent, text=text, command=command, font=ui_font(9, "bold"),
                     bg=BRAND_WHITE, fg=BRAND_BLUE, activebackground="#DCEBFB",
                     activeforeground=BRAND_BLUE, relief="solid", bd=1,
                     highlightbackground=BRAND_SURFACE_2, padx=12, pady=5, cursor="hand2")

def brand_entry(parent, textvariable):
    return tk.Entry(parent, textvariable=textvariable, width=52, state="readonly",
                    readonlybackground=BRAND_WHITE, fg=BRAND_INK, relief="flat",
                    highlightthickness=1, highlightbackground=BRAND_SURFACE_2,
                    font=ui_font(9))

def calculate_video_bitrate(duration, target_mb=TARGET_FILESIZE_MB, audio_kbps=AUDIO_BITRATE_KBPS):
    target_total_kbps = (target_mb * 8 * 1024) / duration
    return target_total_kbps - audio_kbps

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        app_path = os.path.dirname(sys.executable)
    else:
        app_path = os.path.dirname(os.path.abspath(__file__))
    if os.name == 'nt':
        ffmpeg_path  = os.path.join(app_path, 'ffmpeg.exe')
        ffprobe_path = os.path.join(app_path, 'ffprobe.exe')
    else:
        ffmpeg_path  = os.path.join(app_path, 'ffmpeg')
        ffprobe_path = os.path.join(app_path, 'ffprobe')
    if os.path.exists(ffmpeg_path) and os.path.exists(ffprobe_path):
        return ffmpeg_path, ffprobe_path
    try:
        subprocess.run(['ffmpeg','-version'], capture_output=True, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        subprocess.run(['ffprobe','-version'], capture_output=True, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        return 'ffmpeg','ffprobe'
    except Exception:
        return None, None

def get_video_duration(ffprobe_path, input_filepath):
    cmd = [ffprobe_path,'-v','error','-show_entries','format=duration',
           '-of','default=noprint_wrappers=1:nokey=1', input_filepath]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    return float(r.stdout.strip())

def parse_ffmpeg_time(line):
    # Turn an FFmpeg progress line (time=HH:MM:SS.ms) into seconds; None when absent
    match = re.search(r'time=([0-9:.]+)', line)
    if not match:
        return None
    parts = match.group(1).split(':')
    if len(parts) == 3:
        h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
    elif len(parts) == 2:
        h, m, s = 0, int(parts[0]), float(parts[1])
    else:
        h, m, s = 0, 0, float(parts[0])
    return h*3600 + m*60 + s

def format_duration(seconds):
    # Compact English duration: "1 h 2 min", "2 min 5 sec", "45 sec"
    total = max(0, int(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours} h {minutes} min"
    if minutes:
        return f"{minutes} min {secs} sec"
    return f"{secs} sec"

def confirm_long_video(duration, parent=None):
    # Videos over 5 minutes take a long time and lose a lot of quality: always ask first
    if duration <= MAX_WARN_DURATION_SECONDS:
        return True
    message = (
        f"This video is {format_duration(duration)} long (over 5 min).\n"
        "Compression may take a while and quality may drop. Continue?"
    )
    if parent is not None:
        return messagebox.askyesno("BornCode • Video over 5 minutes", message, parent=parent)
    return messagebox.askyesno("BornCode • Video over 5 minutes", message)

def detect_h264_encoder(ffmpeg_path):
    # Auto: use NVENC when a tiny test encode succeeds, else x264. BORNCODE_ENCODER=nvenc|x264 forces.
    forced = os.environ.get("BORNCODE_ENCODER", "auto").lower()
    if forced in ("nvenc", "h264_nvenc"):
        return "h264_nvenc"
    if forced in ("x264", "libx264"):
        return "libx264"
    if ffmpeg_path in _ENCODER_CACHE:
        return _ENCODER_CACHE[ffmpeg_path]
    encoder = "libx264"
    try:
        probe = subprocess.run(
            [ffmpeg_path, "-hide_banner", "-loglevel", "error",
             "-f", "lavfi", "-i", "color=black:s=256x144:r=1", "-frames:v", "1",
             "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True, text=True, timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        if probe.returncode == 0:
            encoder = "h264_nvenc"
    except Exception:
        encoder = "libx264"
    _ENCODER_CACHE[ffmpeg_path] = encoder
    return encoder

def encoder_label(encoder):
    return "NVENC" if encoder == "h264_nvenc" else "x264"

def should_copy_source(input_file):
    # A file already under the Discord limit does not need a lossy re-encode.
    try:
        return os.path.getsize(input_file) <= COPY_MAX_BYTES
    except OSError:
        return False

def build_ffmpeg_command(ffmpeg_path, input_file, output_file, duration,
                         target_mb=TARGET_FILESIZE_MB, audio_kbps=AUDIO_BITRATE_KBPS,
                         encoder="libx264", fast_mode=False):
    # Validate the bitrate and build the FFmpeg command (shared by GUI/CLI/compress_once)
    v_kbps = calculate_video_bitrate(duration, target_mb, audio_kbps)
    if v_kbps <= 0:
        raise RuntimeError("Video is too long for the current file size / audio budget")
    if v_kbps < MIN_VIDEO_BITRATE_KBPS:
        print(f"[Warning] Very low video bitrate: {v_kbps:.2f} kbps")
    if encoder == "h264_nvenc":
        video_args = ['-c:v', 'h264_nvenc', '-preset', 'p1', '-rc', 'vbr', '-tune', 'hq',
                      '-b:v', f'{int(v_kbps)}k']
    else:
        video_args = ['-c:v', 'libx264', '-preset', 'faster', '-b:v', f'{int(v_kbps)}k']
    fast_args = []
    if fast_mode:
        fast_args = ['-vf', "scale=w='min(1280,iw)':h='min(720,ih)':force_original_aspect_ratio=decrease",
                     '-r', '30']
    sync_args = [] if fast_mode else ['-vsync', '0']
    return [ffmpeg_path, '-y', '-i', input_file] + video_args + fast_args + sync_args + [
            '-c:a', 'aac', '-b:a', f'{int(audio_kbps)}k', output_file]

def remove_partial_output(path):
    # Delete an unfinished encode; retry briefly because FFmpeg may still hold the handle.
    if not path:
        return
    for _ in range(20):
        try:
            if os.path.exists(path):
                os.remove(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.1)

def copy_or_remux(ffmpeg_path, input_file, output_file):
    # Copy an already-small MP4 unchanged; remux other containers. Returns True on success.
    try:
        if os.path.splitext(input_file)[1].lower() == ".mp4":
            shutil.copy2(input_file, output_file)
            return True
        subprocess.run(
            [ffmpeg_path, '-y', '-hide_banner', '-loglevel', 'error',
             '-i', input_file, '-c', 'copy', '-movflags', '+faststart', output_file],
            capture_output=True, text=True, check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        return True
    except Exception:
        remove_partial_output(output_file)
        return False

def compress_once(ffmpeg_path, ffprobe_path, input_file, output_file,
                  target_mb=TARGET_FILESIZE_MB, audio_kbps=AUDIO_BITRATE_KBPS,
                  encoder="libx264", fast_mode=False, copy_if_small=True):
    if not os.path.exists(input_file):
        raise FileNotFoundError(input_file)
    if copy_if_small and should_copy_source(input_file):
        if copy_or_remux(ffmpeg_path, input_file, output_file):
            return os.path.getsize(output_file)/(1024*1024)
    dur = get_video_duration(ffprobe_path, input_file)
    cmd = build_ffmpeg_command(ffmpeg_path, input_file, output_file, dur, target_mb, audio_kbps,
                               encoder=encoder, fast_mode=fast_mode)
    print("FFmpeg:", shlex.join(cmd))
    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    except subprocess.CalledProcessError:
        remove_partial_output(output_file)
        raise
    return os.path.getsize(output_file)/(1024*1024)

def show_compress_progress(ffmpeg_cmd, duration, parent=None):
    # Shared progress window for GUI (parent=main window) and CLI (parent=None)
    # The thread only reads stdout; widgets update from the main thread via after()
    # (Tkinter is not thread-safe). Returns True if the user cancelled.
    import threading
    from tkinter import ttk
    win = tk.Tk() if parent is None else tk.Toplevel(parent)
    win.title("BornCode • Compressing…")
    win.geometry("380x150")
    win.resizable(False, False)
    win.configure(bg=BRAND_SURFACE)
    apply_brand_icon(win)
    header_frame = tk.Frame(win, bg=BRAND_SURFACE)
    header_frame.pack(fill='x', pady=(12,0), padx=14)
    tk.Label(header_frame, text="Compressing…", font=ui_font(12, "bold"),
             fg=BRAND_INK, bg=BRAND_SURFACE).pack(side='left')
    state = {'cancelled': False, 'proc': None, 'percent': None, 'done': False}
    def on_cancel():
        state['cancelled'] = True
        if state['proc']:
            state['proc'].terminate()
    cancel_btn = tk.Button(header_frame, text="Cancel", command=on_cancel,
                           font=ui_font(9, "bold"), bg=BRAND_WHITE, fg=BRAND_BLUE,
                           activebackground="#DCEBFB", activeforeground=BRAND_BLUE,
                           relief="solid", bd=1, padx=10, pady=3, cursor="hand2")
    cancel_btn.pack(side='right')
    win.protocol("WM_DELETE_WINDOW", on_cancel)
    style = ttk.Style(win)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("BornCode.Horizontal.TProgressbar", troughcolor=BRAND_SURFACE_2,
                    background=BRAND_BLUE, bordercolor=BRAND_SURFACE,
                    lightcolor=BRAND_BLUE, darkcolor=BRAND_BLUE)
    pb = ttk.Progressbar(win, orient="horizontal", length=340, mode="indeterminate",
                         style="BornCode.Horizontal.TProgressbar")
    pb.pack(pady=12, padx=14)
    percent_label = tk.Label(win, text="", font=ui_font(10, "bold"),
                             fg=BRAND_MUTED, bg=BRAND_SURFACE)
    percent_label.pack()
    pb.start(10)
    def run_ffmpeg():
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        try:
            state['proc'] = subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, text=True,
                                             creationflags=creationflags)
            for line in state['proc'].stdout:
                sec = parse_ffmpeg_time(line)
                if sec is not None and duration > 0:
                    state['percent'] = int((sec/duration)*100)
                if state['cancelled']:
                    state['proc'].terminate()
                    break
            returncode = state['proc'].wait()
            if state['cancelled'] or returncode != 0:
                remove_partial_output(ffmpeg_cmd[-1])
        finally:
            state['done'] = True
    def poll():
        if state['done'] or state['cancelled']:
            pb.stop()  # Stop the indeterminate timer first, or Tcl raises "application has been destroyed"
            win.destroy()
            return
        if state['percent'] is not None:
            pb.stop()
            pb.config(mode="determinate", maximum=100)
            pb['value'] = state['percent']
            percent_label.config(text=f"{state['percent']}%")
        win.after(100, poll)
    threading.Thread(target=run_ffmpeg, daemon=True).start()
    win.grab_set()
    win.after(100, poll)
    if parent is None:
        win.mainloop()
    else:
        parent.wait_window(win)
    if state['cancelled']:
        remove_partial_output(ffmpeg_cmd[-1])
    return state['cancelled']

class App:
    def __init__(self, m, fast_mode=False):
        self.m = m
        m.title(BRAND_TITLE)
        m.geometry("520x540")
        m.resizable(False, False)
        m.configure(bg=BRAND_SURFACE)
        apply_brand_icon(m)
        self.ffmpeg_path, self.ffprobe_path = get_ffmpeg_path()
        if not self.ffmpeg_path or not self.ffprobe_path:
            messagebox.showerror("BornCode • Error", "FFmpeg/ffprobe not found")
            m.destroy(); return
        self.in_var = tk.StringVar(); self.out_var = tk.StringVar()
        self.fast_var = tk.BooleanVar(value=fast_mode)

        header = tk.Frame(m, bg=BRAND_SURFACE)
        header.pack(fill="x", pady=(14, 2), padx=20)
        self._logo = None
        logo_file = resource_path("assets", "brand", "borncode-video-horizontal.png")
        if os.path.exists(logo_file):
            logo = tk.PhotoImage(file=logo_file)
            factor = max(1, round(logo.width() / 260))
            logo = logo.subsample(factor, factor)
            self._logo = logo
            tk.Label(header, image=logo, bg=BRAND_SURFACE).pack()
        tk.Label(header, text="Compress videos for Discord • Right-click on Windows 11",
                 font=ui_font(9), fg=BRAND_MUTED, bg=BRAND_SURFACE).pack(pady=(2, 0))

        card = tk.Frame(m, bg=BRAND_WHITE, highlightbackground=BRAND_SURFACE_2,
                        highlightthickness=1, bd=0)
        card.pack(fill="both", expand=True, padx=20, pady=(8, 12))

        tk.Label(card, text="Source video", font=ui_font(10, "bold"),
                 fg=BRAND_INK, bg=BRAND_WHITE).pack(anchor="w", padx=16, pady=(14, 3))
        brand_entry(card, self.in_var).pack(fill="x", padx=16)
        brand_button(card, "Choose file", self.pick_in).pack(anchor="w", padx=16, pady=(6, 10))

        tk.Label(card, text="Output video", font=ui_font(10, "bold"),
                 fg=BRAND_INK, bg=BRAND_WHITE).pack(anchor="w", padx=16, pady=(0, 3))
        brand_entry(card, self.out_var).pack(fill="x", padx=16)
        brand_button(card, "Save location", self.pick_out).pack(anchor="w", padx=16, pady=(6, 8))

        tk.Checkbutton(card, text="Fast mode (720p · 30 fps)", variable=self.fast_var,
                       font=ui_font(9), fg=BRAND_MUTED, bg=BRAND_WHITE,
                       activebackground=BRAND_WHITE, activeforeground=BRAND_BLUE,
                       selectcolor=BRAND_WHITE, cursor="hand2").pack(anchor="w", padx=14, pady=(0, 6))

        brand_button(card, "Compress to ~9MB", self.run, primary=True).pack(
            fill="x", padx=16, pady=(0, 10))

        self.status = tk.StringVar(value="Status: Ready")
        tk.Label(card, textvariable=self.status, font=ui_font(10, "bold"),
                 fg=BRAND_MUTED, bg=BRAND_WHITE).pack(pady=(0, 12))

    def pick_in(self):
        f=filedialog.askopenfilename(title="Select video file",
            filetypes=(("Video","*.mp4;*.mkv;*.avi;*.mov;*.webm"),("All","*.*")))
        if f:
            self.in_var.set(f)
            d,fn=os.path.split(f); name,_=os.path.splitext(fn)
            self.out_var.set(os.path.join(d,f"{name}_compressed_9mb.mp4"))

    def pick_out(self):
        d,fn=os.path.split(self.out_var.get()) if self.out_var.get() else (None,None)
        f=filedialog.asksaveasfilename(title="Output location",initialdir=d,initialfile=fn,
            defaultextension=".mp4",filetypes=(("MP4","*.mp4"),("All","*.*")))
        if f: self.out_var.set(f)

    def run(self):
        i, o = self.in_var.get(), self.out_var.get()
        if not i or not o:
            messagebox.showwarning("BornCode • Incomplete information",
                                   "Please choose both a source and an output file."); return
        if should_copy_source(i):
            self.status.set("Status: Already under 10 MB — copying…")
            if copy_or_remux(self.ffmpeg_path, i, o):
                mb = os.path.getsize(o) / (1024 * 1024)
                self.status.set(f"Finished (copied): {mb:.2f} MB")
                messagebox.showinfo("BornCode • Already small enough",
                                    f"Copied without re-encoding.\n{o}\n{mb:.2f} MB")
                return
        self.status.set("Status: Compressing…")
        try:
            dur = get_video_duration(self.ffprobe_path, i)
            encoder = detect_h264_encoder(self.ffmpeg_path)
            ffmpeg_cmd = build_ffmpeg_command(self.ffmpeg_path, i, o, dur,
                                              encoder=encoder, fast_mode=self.fast_var.get())
            if not confirm_long_video(dur, parent=self.m):
                self.status.set("Compression cancelled")
                return
            self.status.set(f"Status: Compressing with {encoder_label(encoder)}…")
            cancelled = show_compress_progress(ffmpeg_cmd, dur, parent=self.m)
            if not cancelled:
                mb = os.path.getsize(o) / (1024 * 1024)
                self.status.set(f"Finished: {mb:.2f} MB")
                messagebox.showinfo("BornCode • Compression successful", f"{o}\n{mb:.2f} MB")
            else:
                self.status.set("Compression cancelled")
        except subprocess.CalledProcessError as e:
            self.status.set("FFmpeg error")
            messagebox.showerror("BornCode • FFmpeg error", e.stderr[:500] + " ...")
        except Exception as e:
            self.status.set("Error")
            messagebox.showerror("BornCode • Error", str(e))

def cli_entry(p, fast_mode=False):
    # CLI mode: the source video path comes from the first argument
    ff,fp=get_ffmpeg_path()
    if not ff or not fp:
        print("FFmpeg/ffprobe not found")
        sys.exit(1)
    d,fn=os.path.split(p)
    name,_=os.path.splitext(fn)
    out=os.path.join(d,f"{name}_compressed_9mb.mp4")
    try:
        if should_copy_source(p) and copy_or_remux(ff, p, out):
            mb = os.path.getsize(out) / (1024 * 1024)
            print(f"OK (copied, no re-encode): {out} ({mb:.2f} MB)")
            root2 = tk.Tk()
            root2.withdraw()
            messagebox.showinfo("BornCode • Already small enough",
                                f"Copied without re-encoding.\n{out}\n{mb:.2f} MB")
            root2.destroy()
            sys.exit(0)
        dur = get_video_duration(fp, p)
        encoder = detect_h264_encoder(ff)
        ffmpeg_cmd = build_ffmpeg_command(ff, p, out, dur, encoder=encoder, fast_mode=fast_mode)
        if not confirm_long_video(dur):
            print("Cancelled: user declined a video over 5 minutes")
            sys.exit(1)
        print(f"Encoder: {encoder_label(encoder)}" + (" (fast 720p/30)" if fast_mode else ""))
        cancelled = show_compress_progress(ffmpeg_cmd, dur)
        if not cancelled:
            mb = os.path.getsize(out) / (1024 * 1024)
            print(f"OK: {out} ({mb:.2f} MB)")
            root2 = tk.Tk()
            root2.withdraw()
            messagebox.showinfo("BornCode • Compression successful", f"{out}\n{mb:.2f} MB")
            root2.destroy()
            sys.exit(0)
        else:
            print("Compression cancelled")
            sys.exit(1)
    except Exception as e:
        print("ERR:",e)
        # Also show a dialog: right-click/drag users do not see a console
        err_root = tk.Tk(); err_root.withdraw()
        messagebox.showerror("BornCode • Error", str(e))
        err_root.destroy()
        sys.exit(2)

# >>> rust-anything: parse-ffmpeg-time-rs is on. `rust-anything disable ./rust/parse-ffmpeg-time-rs` removes this block.
def _rust_anything_parse_ffmpeg_time_rs():
    import importlib, os, sys
    mode = os.environ.get("RUST_ANYTHING_MODE")
    if mode == "old" or os.environ.get("RUST_ANYTHING_UNIT_PARSE_FFMPEG_TIME") == "original":
        return
    at = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "./rust/parse-ffmpeg-time-rs/python"))
    sys.path.insert(0, at)
    try:
        native = importlib.import_module("parse_ffmpeg_time_rs")
    except ImportError:
        if mode == "new":
            raise
        return
    finally:
        sys.path.remove(at)
    globals().update({name: getattr(native, name) for name in ["parse_ffmpeg_time"]})


_rust_anything_parse_ffmpeg_time_rs()
del _rust_anything_parse_ffmpeg_time_rs
# <<< rust-anything: parse-ffmpeg-time-rs

if __name__=="__main__":
    args = [a for a in sys.argv[1:] if a != "--fast"]
    fast_mode = "--fast" in sys.argv[1:] or os.environ.get("BORNCODE_FAST") == "1"
    if args:
        cli_entry(args[0], fast_mode=fast_mode)
    else:
        root=tk.Tk(); App(root, fast_mode=fast_mode); root.mainloop()
