# app.py — GUI + CLI สำหรับบีบอัด ~9MB
import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess, os, re, shlex, sys

TARGET_FILESIZE_MB = 8.2
AUDIO_BITRATE_KBPS = 128
MIN_VIDEO_BITRATE_KBPS = 64
MAX_WARN_DURATION_SECONDS = 300  # 5 นาที: เตือนก่อนบีบอัดวิดีโอยาว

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
    # แปลงบรรทัด progress ของ ffmpeg (time=HH:MM:SS.ms) เป็นวินาที; คืน None ถ้าไม่พบ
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

def format_duration_thai(seconds):
    # แสดงความยาววิดีโอเป็นข้อความไทยแบบสั้น (ชั่วโมง/นาที/วินาที)
    total = max(0, int(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours} ชั่วโมง {minutes} นาที"
    if minutes:
        return f"{minutes} นาที {secs} วินาที"
    return f"{secs} วินาที"

def confirm_long_video(duration, parent=None):
    # วิดีโอที่ยาวเกิน 5 นาทีจะใช้เวลาบีบอัดนานและคุณภาพอาจลดลง: ถามก่อนทุกครั้ง
    if duration <= MAX_WARN_DURATION_SECONDS:
        return True
    message = (
        f"วิดีโอนี้ยาว {format_duration_thai(duration)} (เกิน 5 นาที)\n\n"
        "การบีบอัดอาจใช้เวลานาน และคุณภาพวิดีโออาจลดลงมาก\n"
        "ต้องการบีบอัดต่อหรือไม่?"
    )
    if parent is not None:
        return messagebox.askyesno("วิดีโอยาวเกิน 5 นาที", message, parent=parent)
    return messagebox.askyesno("วิดีโอยาวเกิน 5 นาที", message)

def build_ffmpeg_command(ffmpeg_path, input_file, output_file, duration,
                         target_mb=TARGET_FILESIZE_MB, audio_kbps=AUDIO_BITRATE_KBPS):
    # ตรวจสอบบิตเรตและสร้างคำสั่ง FFmpeg (ใช้ร่วมกันทั้ง GUI/CLI/compress_once)
    v_kbps = calculate_video_bitrate(duration, target_mb, audio_kbps)
    if v_kbps <= 0:
        raise RuntimeError("วิดีโอยาวเกินไปสำหรับงบขนาดไฟล์/เสียงปัจจุบัน")
    if v_kbps < MIN_VIDEO_BITRATE_KBPS:
        print(f"[เตือน] บิตเรตวิดีโอต่ำมาก: {v_kbps:.2f} kbps")
    return [ffmpeg_path,'-y','-i',input_file,'-c:v','libx264','-b:v',f'{int(v_kbps)}k',
            '-preset','medium','-vsync','0','-c:a','aac','-b:a',f'{int(audio_kbps)}k', output_file]

def compress_once(ffmpeg_path, ffprobe_path, input_file, output_file,
                  target_mb=TARGET_FILESIZE_MB, audio_kbps=AUDIO_BITRATE_KBPS):
    if not os.path.exists(input_file):
        raise FileNotFoundError(input_file)
    dur = get_video_duration(ffprobe_path, input_file)
    cmd = build_ffmpeg_command(ffmpeg_path, input_file, output_file, dur, target_mb, audio_kbps)
    print("FFmpeg:", shlex.join(cmd))
    subprocess.run(cmd, capture_output=True, text=True, check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    return os.path.getsize(output_file)/(1024*1024)

def show_compress_progress(ffmpeg_cmd, duration, parent=None):
    # หน้าต่าง progress ใช้ร่วมกันทั้งโหมด GUI (parent=หน้าต่างหลัก) และ CLI (parent=None)
    # thread อ่าน stdout อย่างเดียว ส่วน widget อัปเดตจาก main thread ผ่าน after()
    # (Tkinter ไม่ thread-safe) คืนค่า True ถ้าผู้ใช้กดยกเลิก
    import threading
    from tkinter import ttk
    win = tk.Tk() if parent is None else tk.Toplevel(parent)
    win.title("กำลังบีบอัด…")
    win.geometry("350x120")
    win.resizable(False, False)
    header_frame = tk.Frame(win)
    header_frame.pack(fill='x', pady=(8,0), padx=8)
    tk.Label(header_frame, text="กำลังบีบอัด…", font=("Arial", 12)).pack(side='left')
    state = {'cancelled': False, 'proc': None, 'percent': None, 'done': False}
    def on_cancel():
        state['cancelled'] = True
        if state['proc']:
            state['proc'].terminate()
    cancel_btn = tk.Button(header_frame, text="ยกเลิก", command=on_cancel)
    cancel_btn.pack(side='right')
    pb = ttk.Progressbar(win, orient="horizontal", length=300, mode="indeterminate")
    pb.pack(pady=10, padx=10)
    percent_label = tk.Label(win, text="")
    percent_label.pack()
    pb.start(10)
    def run_ffmpeg():
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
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
        state['proc'].wait()
        state['done'] = True
    def poll():
        if state['done'] or state['cancelled']:
            pb.stop()  # หยุด timer ของ indeterminate ก่อน ไม่งั้น Tcl ฟ้อง "application has been destroyed"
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
    return state['cancelled']

class App:
    def __init__(self, m):
        self.m=m
        m.title("โปรแกรมบีบอัดวิดีโอ (~9MB)")
        m.geometry("500x350")
        self.ffmpeg_path, self.ffprobe_path = get_ffmpeg_path()
        if not self.ffmpeg_path or not self.ffprobe_path:
            messagebox.showerror("Error","ไม่พบ FFmpeg/ffprobe")
            m.destroy(); return
        self.in_var=tk.StringVar(); self.out_var=tk.StringVar()
        tk.Label(m,text="ไฟล์วิดีโอต้นฉบับ:").pack(pady=5)
        tk.Entry(m,textvariable=self.in_var,width=50,state='readonly').pack(pady=5)
        tk.Button(m,text="เลือกไฟล์",command=self.pick_in).pack(pady=5)
        tk.Label(m,text="ไฟล์วิดีโอผลลัพธ์:").pack(pady=5)
        tk.Entry(m,textvariable=self.out_var,width=50,state='readonly').pack(pady=5)
        tk.Button(m,text="เลือกที่จัดเก็บ",command=self.pick_out).pack(pady=5)
        tk.Button(m,text="เริ่มบีบอัดให้ได้ ~9MB",bg="lightblue",command=self.run).pack(pady=20,ipady=10)
        self.status=tk.StringVar(value="สถานะ: พร้อมทำงาน")
        tk.Label(m,textvariable=self.status).pack(pady=10)

    def pick_in(self):
        f=filedialog.askopenfilename(title="เลือกไฟล์วิดีโอ",
            filetypes=(("Video","*.mp4;*.mkv;*.avi;*.mov;*.webm"),("All","*.*")))
        if f:
            self.in_var.set(f)
            d,fn=os.path.split(f); name,_=os.path.splitext(fn)
            self.out_var.set(os.path.join(d,f"{name}_compressed_9mb.mp4"))

    def pick_out(self):
        d,fn=os.path.split(self.out_var.get()) if self.out_var.get() else (None,None)
        f=filedialog.asksaveasfilename(title="ตำแหน่งผลลัพธ์",initialdir=d,initialfile=fn,
            defaultextension=".mp4",filetypes=(("MP4","*.mp4"),("All","*.*")))
        if f: self.out_var.set(f)

    def run(self):
        i, o = self.in_var.get(), self.out_var.get()
        if not i or not o:
            messagebox.showwarning("ข้อมูลไม่ครบ", "กรุณาเลือกไฟล์ต้นฉบับและผลลัพธ์"); return
        self.status.set("สถานะ: กำลังบีบอัด...")
        try:
            dur = get_video_duration(self.ffprobe_path, i)
            ffmpeg_cmd = build_ffmpeg_command(self.ffmpeg_path, i, o, dur)
            if not confirm_long_video(dur, parent=self.m):
                self.status.set("ยกเลิกการบีบอัด")
                return
            cancelled = show_compress_progress(ffmpeg_cmd, dur, parent=self.m)
            if not cancelled:
                mb = os.path.getsize(o) / (1024 * 1024)
                self.status.set(f"เสร็จสิ้น: {mb:.2f} MB"); messagebox.showinfo("OK", f"{o}\n{mb:.2f} MB")
            else:
                self.status.set("ยกเลิกการบีบอัด")
        except subprocess.CalledProcessError as e:
            self.status.set("FFmpeg ผิดพลาด"); messagebox.showerror("FFmpeg", e.stderr[:500] + " ...")
        except Exception as e:
            self.status.set("ผิดพลาด"); messagebox.showerror("Error", str(e))

def cli_entry(p):
    # ฟังก์ชันสำหรับโหมด CLI (Command Line Interface)
    # รับ path ของไฟล์วิดีโอต้นฉบับจาก argument
    ff,fp=get_ffmpeg_path()  # หา path ffmpeg และ ffprobe
    if not ff or not fp:
        print("ไม่พบ FFmpeg/ffprobe")  # แจ้งเตือนถ้าไม่พบ ffmpeg/ffprobe
        sys.exit(1)
    d,fn=os.path.split(p)
    name,_=os.path.splitext(fn)
    out=os.path.join(d,f"{name}_compressed_9mb.mp4")  # สร้างชื่อไฟล์ผลลัพธ์
    try:
        dur = get_video_duration(fp, p)
        ffmpeg_cmd = build_ffmpeg_command(ff, p, out, dur)  # ตรวจสอบบิตเรตก่อนเริ่ม (เหมือนโหมด GUI)
        if not confirm_long_video(dur):
            print("ยกเลิก: ผู้ใช้ไม่ต้องการบีบอัดวิดีโอที่ยาวเกิน 5 นาที")
            sys.exit(1)
        cancelled = show_compress_progress(ffmpeg_cmd, dur)
        if not cancelled:
            mb = os.path.getsize(out) / (1024 * 1024)
            print(f"OK: {out} ({mb:.2f} MB)")
            root2 = tk.Tk()
            root2.withdraw()
            messagebox.showinfo("บีบอัดสำเร็จ", f"{out}\n{mb:.2f} MB")
            root2.destroy()
            sys.exit(0)
        else:
            print("ยกเลิกการบีบอัด")
            sys.exit(1)
    except Exception as e:
        print("ERR:",e)
        # แสดง dialog ด้วย เพราะผู้ใช้คลิกขวา/ลากไฟล์มองไม่เห็น console
        err_root = tk.Tk(); err_root.withdraw()
        messagebox.showerror("Error", str(e))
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
    if len(sys.argv)>=2:
        cli_entry(sys.argv[1])
    else:
        root=tk.Tk(); App(root); root.mainloop()
