from components.model import Model
from components.model import MsgTypes
from components.model import Direction
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from tkinter import filedialog
import numpy as np
from PIL import Image, ImageTk

PASSWORD = "your_password"


class Morty(tk.Tk):
    def __init__(self):
        super().__init__()
        self.model = Model(self.handler, verbose=True, password=PASSWORD)
        self.title("Microscopy ORienTed proxY")
        self.minsize(560, 500)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.imgwind = ImageWindow(self)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self._build_connection_bar()
        self._build_notebook()
        self._build_log_panel()

    def _build_connection_bar(self):
        frame = ttk.LabelFrame(self, text="Connection", padding=5)
        frame.grid(row=0, column=0, padx=8, pady=(8, 4), sticky="ew")
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_columnconfigure(3, weight=0)

        ttk.Label(frame, text="Host:").grid(row=0, column=0, padx=(4, 2), pady=4, sticky="w")
        self.host_entry = ttk.Entry(frame)
        self.host_entry.insert(0, "localhost")
        self.host_entry.grid(row=0, column=1, padx=(2, 8), pady=4, sticky="ew")

        ttk.Label(frame, text="Port:").grid(row=0, column=2, padx=(4, 2), pady=4, sticky="w")
        self.port_entry = ttk.Entry(frame, width=8)
        self.port_entry.insert(0, "1234")
        self.port_entry.grid(row=0, column=3, padx=(2, 8), pady=4)

        self.connect_button = ttk.Button(frame, text="Connect", command=self.connect)
        self.connect_button.grid(row=0, column=4, padx=4, pady=4)

        self.disconnect_button = ttk.Button(frame, text="Disconnect", command=self.disconnect)
        self.disconnect_button.grid(row=0, column=5, padx=4, pady=4)

        self.status_label = ttk.Label(frame, text="⬤  Disconnected", foreground="red")
        self.status_label.grid(row=0, column=6, padx=(12, 4), pady=4)

    def _build_notebook(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=1, column=0, padx=8, pady=4, sticky="nsew")
        self._build_camera_tab()
        self._build_focus_tab()
        self._build_pol_lctf_tab()
        self._build_acq_tab()

    def _build_camera_tab(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="  Camera  ")
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_columnconfigure(3, weight=1)

        ttk.Label(tab, text="Exposure [ms]:").grid(row=0, column=0, padx=5, pady=6, sticky="w")
        self.exposure_entry = ttk.Entry(tab)
        self.exposure_entry.insert(0, "100.0")
        self.exposure_entry.bind('<Return>', self.send_exposure)
        self.exposure_entry.bind('<FocusOut>', self.send_exposure)
        self.exposure_entry.grid(row=0, column=1, padx=5, pady=6, sticky="ew")

        ttk.Label(tab, text="Gain [-]:").grid(row=0, column=2, padx=5, pady=6, sticky="w")
        self.gain_entry = ttk.Entry(tab)
        self.gain_entry.insert(0, "1.0")
        self.gain_entry.bind('<Return>', self.send_gain)
        self.gain_entry.bind('<FocusOut>', self.send_gain)
        self.gain_entry.grid(row=0, column=3, padx=5, pady=6, sticky="ew")

        ttk.Separator(tab, orient="horizontal").grid(row=1, column=0, columnspan=4, sticky="ew", pady=6)

        btn_frame = ttk.Frame(tab)
        btn_frame.grid(row=2, column=0, columnspan=4, pady=4)

        self.snapshot_button = ttk.Button(btn_frame, text="Snapshot", command=self.get_snapshot)
        self.snapshot_button.pack(side="left", padx=10)

        self.live_button = ttk.Button(btn_frame, text="⬤  LIVE  OFF", command=self.toggle_live)
        self.live_button.pack(side="left", padx=10)

    def _build_focus_tab(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="  Focusing  ")
        tab.grid_columnconfigure(0, weight=1)

        # ---- Position row ----
        pos_frame = ttk.LabelFrame(tab, text="Position", padding=8)
        pos_frame.grid(row=0, column=0, padx=4, pady=4, sticky="ew")
        pos_frame.grid_columnconfigure(1, weight=1)
        pos_frame.grid_columnconfigure(3, weight=1)

        ttk.Label(pos_frame, text="Current [mm]:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.focus_current_entry = ttk.Entry(pos_frame, state="disabled")
        self._entry_set(self.focus_current_entry, "N/A")
        self.focus_current_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(pos_frame, text="GoTo [mm]:").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.focus_goto_entry = ttk.Entry(pos_frame)
        self.focus_goto_entry.insert(0, "0.0")
        self.focus_goto_entry.grid(row=0, column=3, padx=5, pady=5, sticky="ew")

        btn_row = ttk.Frame(pos_frame)
        btn_row.grid(row=1, column=0, columnspan=4, pady=(4, 0))
        self.focus_home_button = ttk.Button(btn_row, text="⌂ Home", command=self.focus_home)
        self.focus_home_button.pack(side="left", padx=6)
        self.focus_goto_button = ttk.Button(btn_row, text="GoTo →", command=self.focus_goto)
        self.focus_goto_button.pack(side="left", padx=6)

        # ---- Step controls ----
        step_frame = ttk.LabelFrame(tab, text="Step Control", padding=8)
        step_frame.grid(row=1, column=0, padx=4, pady=8, sticky="ew")

        for col, (label, up_cmd, down_cmd) in enumerate([
            ("Coarse  ±1 mm",  self.focus_up_coarse, self.focus_down_coarse),
            ("Fine  ±0.1 mm",  self.focus_up_fine,   self.focus_down_fine),
        ]):
            f = ttk.LabelFrame(step_frame, text=label, padding=6)
            f.grid(row=0, column=col, padx=12, pady=4)
            ttk.Button(f, text="▲", command=up_cmd,   width=5).pack(pady=2)
            ttk.Button(f, text="▼", command=down_cmd, width=5).pack(pady=2)

        jog_frame = ttk.LabelFrame(step_frame, text="Jog", padding=6)
        jog_frame.grid(row=0, column=2, padx=12, pady=4)
        ttk.Label(jog_frame, text="Step [mm]:").pack()
        self.focus_step_entry = ttk.Entry(jog_frame, width=8)
        self.focus_step_entry.insert(0, "0.01")
        self.focus_step_entry.bind('<Return>', self.send_jog)
        self.focus_step_entry.bind('<FocusOut>', self.send_jog)
        self.focus_step_entry.pack(pady=3)
        jog_btn_row = ttk.Frame(jog_frame)
        jog_btn_row.pack()
        self.focus_up_step_button = ttk.Button(jog_btn_row, text="▲", command=self.focus_up_step, width=4)
        self.focus_up_step_button.pack(side="left", padx=2, pady=2)
        self.focus_down_step_button = ttk.Button(jog_btn_row, text="▼", command=self.focus_down_step, width=4)
        self.focus_down_step_button.pack(side="left", padx=2, pady=2)

    def _build_pol_lctf_tab(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="  Polarization & LCTF  ")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)

        # ---- PSG ----
        psg_frame = ttk.LabelFrame(tab, text="PSG — Polarization State Generator", padding=8)
        psg_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        psg_frame.grid_columnconfigure(0, weight=1)

        ttk.Label(psg_frame, text="Rotator [deg]:").grid(row=0, column=0, padx=5, pady=(5, 2), sticky="w")
        self.rot1_entry = ttk.Entry(psg_frame)
        self.rot1_entry.insert(0, "N/A")
        self.rot1_entry.bind('<Return>', self.rot1_goto)
        self.rot1_entry.bind('<FocusOut>', self.rot1_goto)
        self.rot1_entry.grid(row=1, column=0, padx=5, pady=2, sticky="ew")
        ttk.Button(psg_frame, text="⌂ Home", command=self._rot1_home).grid(row=2, column=0, padx=5, pady=8)

        # ---- PSA ----
        psa_frame = ttk.LabelFrame(tab, text="PSA — Polarization State Analyzer", padding=8)
        psa_frame.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        psa_frame.grid_columnconfigure(0, weight=1)

        ttk.Label(psa_frame, text="Rotator [deg]:").grid(row=0, column=0, padx=5, pady=(5, 2), sticky="w")
        self.rot2_entry = ttk.Entry(psa_frame)
        self.rot2_entry.insert(0, "N/A")
        self.rot2_entry.bind('<Return>', self.rot2_goto)
        self.rot2_entry.bind('<FocusOut>', self.rot2_goto)
        self.rot2_entry.grid(row=1, column=0, padx=5, pady=2, sticky="ew")
        ttk.Button(psa_frame, text="⌂ Home", command=self._rot2_home).grid(row=2, column=0, padx=5, pady=8)

        ttk.Separator(psa_frame, orient="horizontal").grid(row=3, column=0, sticky="ew", padx=5, pady=4)

        ttk.Label(psa_frame, text="Filter position:").grid(row=4, column=0, padx=5, pady=(4, 2), sticky="w")
        flt_row = ttk.Frame(psa_frame)
        flt_row.grid(row=5, column=0, padx=5, pady=2)
        self.flt1_selected = tk.IntVar(value=-1)
        self.flt1_trace = self.flt1_selected.trace_add('write', self.flt1_goto)
        for i in range(4):
            ttk.Radiobutton(flt_row, text=str(i + 1), value=i, variable=self.flt1_selected).pack(side="left", padx=5)
        ttk.Button(psa_frame, text="⌂ Home", command=self._flt1_home).grid(row=6, column=0, padx=5, pady=8)

        # ---- LCTF ----
        lctf_frame = ttk.LabelFrame(tab, text="LCTF — Liquid Crystal Tunable Filter", padding=8)
        lctf_frame.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="ew")
        for col in range(4):
            lctf_frame.grid_columnconfigure(col, weight=1)

        # Wavelength
        wl_col = ttk.Frame(lctf_frame)
        wl_col.grid(row=0, column=0, padx=10, pady=5, sticky="n")
        ttk.Label(wl_col, text="Wavelength [nm]:").pack(anchor="w")
        self.lam_entry = ttk.Entry(wl_col, width=12)
        self.lam_entry.insert(0, "N/A")
        self.lam_entry.bind('<Return>', self.lam_set)
        self.lam_entry.bind('<FocusOut>', self.lam_set)
        self.lam_entry.pack(pady=3)

        # Blackout
        black_col = ttk.LabelFrame(lctf_frame, text="Blackout", padding=6)
        black_col.grid(row=0, column=1, padx=10, pady=5, sticky="n")
        self.black_selected = tk.IntVar(value=0)
        self.black_trace = self.black_selected.trace_add('write', self.black_set)
        ttk.Radiobutton(black_col, text="Off", value=0, variable=self.black_selected).pack(anchor="w")
        ttk.Radiobutton(black_col, text="On",  value=1, variable=self.black_selected).pack(anchor="w")

        # Status
        status_col = ttk.Frame(lctf_frame)
        status_col.grid(row=0, column=2, padx=10, pady=5, sticky="n")
        ttk.Label(status_col, text="Temperature [°C]:").pack(anchor="w")
        self.hs_temp_entry = ttk.Entry(status_col, width=12, state="disabled")
        self._entry_set(self.hs_temp_entry, "N/A")
        self.hs_temp_entry.pack(pady=3)
        ttk.Label(status_col, text="Status:").pack(anchor="w")
        self.hs_status_entry = ttk.Entry(status_col, width=12, state="disabled")
        self._entry_set(self.hs_status_entry, "N/A")
        self.hs_status_entry.pack(pady=3)

        # Range
        range_col = ttk.Frame(lctf_frame)
        range_col.grid(row=0, column=3, padx=10, pady=5, sticky="n")
        ttk.Label(range_col, text="Min [nm]:").pack(anchor="w")
        self.hs_min_entry = ttk.Entry(range_col, width=12, state="disabled")
        self._entry_set(self.hs_min_entry, "N/A")
        self.hs_min_entry.pack(pady=3)
        ttk.Label(range_col, text="Max [nm]:").pack(anchor="w")
        self.hs_max_entry = ttk.Entry(range_col, width=12, state="disabled")
        self._entry_set(self.hs_max_entry, "N/A")
        self.hs_max_entry.pack(pady=3)

    def _build_acq_tab(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="  Acquisition  ")
        tab.grid_columnconfigure(1, weight=1)

        ttk.Label(tab, text="Script file:").grid(row=0, column=0, padx=5, pady=8, sticky="w")
        self.acq_entry = ttk.Entry(tab)
        self.acq_entry.insert(0, "N/A")
        self.acq_entry.grid(row=0, column=1, padx=5, pady=8, sticky="ew")
        ttk.Button(tab, text="📁  Browse", command=self.acq_select).grid(row=0, column=2, padx=5, pady=8)
        self.acq_run_btn = ttk.Button(tab, text="▶  Run", command=self.acq_run)
        self.acq_run_btn.grid(row=0, column=3, padx=5, pady=8)

    def _build_log_panel(self):
        frame = ttk.LabelFrame(self, text="Log", padding=5)
        frame.grid(row=2, column=0, padx=8, pady=(4, 8), sticky="ew")
        frame.grid_columnconfigure(1, weight=1)

        ttk.Label(frame, text="Message:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.message_entry = ttk.Entry(frame)
        self.message_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.send_button = ttk.Button(frame, text="Send", command=self.send_message)
        self.send_button.grid(row=0, column=2, padx=5, pady=5)

        self.received_messages = ScrolledText(frame, height=8)
        self.received_messages.grid(row=1, column=0, columnspan=3, padx=5, pady=5, sticky="ew")
        self.received_messages.config(state=tk.DISABLED)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _entry_set(entry, value):
        """Update a disabled/readonly ttk.Entry."""
        entry.configure(state="normal")
        entry.delete(0, tk.END)
        entry.insert(0, value)
        entry.configure(state="disabled")

    def _update_live_button(self, live: bool = False):
        if live:
            self.live_button.configure(text="⬤  LIVE   ON")
        else:
            self.live_button.configure(text="⬤  LIVE  OFF")

    def _set_connected(self, connected: bool):
        if connected:
            self.status_label.configure(text="⬤  Connected", foreground="green")
        else:
            self.status_label.configure(text="⬤  Disconnected", foreground="red")

    # ------------------------------------------------------------------
    # Callbacks — connection
    # ------------------------------------------------------------------

    def connect(self):
        self.connect_button.focus_set()
        self.model.host = self.host_entry.get()
        self.model.connect()
        self._set_connected(True)

    def disconnect(self):
        self.disconnect_button.focus_set()
        self.model.disconnect()
        self._set_connected(False)

    # ------------------------------------------------------------------
    # Callbacks — camera
    # ------------------------------------------------------------------

    def send_exposure(self, event):
        self.model.cam_exposure = self.exposure_entry.get()

    def send_gain(self, event):
        self.model.cam_gain = self.gain_entry.get()

    def get_snapshot(self):
        self.snapshot_button.focus_set()
        self.model.cam_request_snapshot()
        self._update_live_button(False)

    def toggle_live(self):
        self.live_button.focus_set()
        self.model.cam_toggle_live()
        self._update_live_button(self.model.cam_live)

    # ------------------------------------------------------------------
    # Callbacks — focus
    # ------------------------------------------------------------------

    def focus_home(self):
        self.focus_home_button.focus_set()
        self.model.focus_home()

    def focus_goto(self):
        self.focus_goto_button.focus_set()
        self.model.focus_position = self.focus_goto_entry.get()

    def focus_up_coarse(self):
        self.model.focus_step_major(Direction.UP)

    def focus_down_coarse(self):
        self.model.focus_step_major(Direction.DOWN)

    def focus_up_fine(self):
        self.model.focus_step_minor(Direction.UP)

    def focus_down_fine(self):
        self.model.focus_step_minor(Direction.DOWN)

    def focus_up_step(self):
        self.focus_up_step_button.focus_set()
        self.model.focus_step_jog(Direction.UP)

    def focus_down_step(self):
        self.focus_down_step_button.focus_set()
        self.model.focus_step_jog(Direction.DOWN)

    def send_jog(self, event):
        self.model.focus_jogstep = self.focus_step_entry.get()

    # ------------------------------------------------------------------
    # Callbacks — polarization
    # ------------------------------------------------------------------

    def _rot1_home(self):
        self.model.rot1_home()

    def rot1_goto(self, event):
        self.model.rot1_position = self.rot1_entry.get()

    def _rot2_home(self):
        self.model.rot2_home()

    def rot2_goto(self, event):
        self.model.rot2_position = self.rot2_entry.get()

    def _flt1_home(self):
        self.model.flt1_home()

    def flt1_goto(self, *args):
        self.model.flt1_position = self.flt1_selected.get()

    # ------------------------------------------------------------------
    # Callbacks — LCTF
    # ------------------------------------------------------------------

    def lam_set(self, event):
        val = self.lam_entry.get()
        try:
            fval = float(val)
        except ValueError:
            self.log_message(f"ERROR: '{val}' is not a valid wavelength")
            return
        if self.model.lam_min <= fval <= self.model.lam_max:
            self.model.lam_value = val
        else:
            self.log_message(f"ERROR: {val} nm is out of range [{self.model.lam_min}, {self.model.lam_max}]")
            self.model.hs_get_status()

    def black_set(self, *args):
        self.model.black_value = self.black_selected.get()

    # ------------------------------------------------------------------
    # Callbacks — acquisition
    # ------------------------------------------------------------------

    def acq_select(self):
        file_path = filedialog.askopenfilename(
            title="Load .input acquisition script",
            filetypes=[("Input files", "*.input")]
        )
        if file_path:
            self.acq_entry.delete(0, tk.END)
            self.acq_entry.insert(0, file_path)

    def acq_run(self):
        path = self.acq_entry.get()
        with open(path, "r") as fh:
            file_content = fh.read()
        self.model.sender(file_content, MsgTypes.ACQ)

    # ------------------------------------------------------------------
    # Callbacks — message
    # ------------------------------------------------------------------

    def send_message(self):
        self.send_button.focus_set()
        self.model.sender(self.message_entry.get(), MsgTypes.MSG)

    # ------------------------------------------------------------------
    # Handler — model → GUI updates
    # ------------------------------------------------------------------

    def handler(self, msg, type):
        if type == MsgTypes.MSG:
            if msg != "Received":
                self.log_message(msg)

        elif type == MsgTypes.HRB:
            self.log_message("Received heartbeat")

        elif type == MsgTypes.VAL:
            module = msg.get("module")
            field  = msg.get("field")

            if module == "focus":
                if field == "positionMM":
                    pos = round(float(msg["value"]), 3)
                    self._entry_set(self.focus_current_entry, f"{pos:.3f}")

            elif module == "cam":
                if field == "Exposure":
                    self.exposure_entry.delete(0, tk.END)
                    self.exposure_entry.insert(0, f"{round(float(msg['value']), 1):.1f}")
                elif field == "Gain":
                    self.gain_entry.delete(0, tk.END)
                    self.gain_entry.insert(0, f"{round(float(msg['value']), 1):.1f}")

            elif module == "polarization":
                sub = msg.get("submodule")
                if sub == "rot1":
                    pos = round(float(msg["value"]), 5)
                    self.rot1_entry.delete(0, tk.END)
                    self.rot1_entry.insert(0, f"{pos:.3f}")
                elif sub == "rot2":
                    pos = round(float(msg["value"]), 5)
                    self.rot2_entry.delete(0, tk.END)
                    self.rot2_entry.insert(0, f"{pos:.3f}")
                elif sub == "flt1":
                    pos = int(msg["value"])
                    self.flt1_selected.trace_remove('write', self.flt1_trace)
                    self.flt1_selected.set(pos)
                    self.flt1_trace = self.flt1_selected.trace_add('write', self.flt1_goto)

            elif module == "hyperspectral":
                if field == "wavelength":
                    lam = round(float(msg["value"]), 5)
                    self.lam_entry.delete(0, tk.END)
                    self.lam_entry.insert(0, f"{lam:.3f}")
                elif field == "black":
                    black = msg["value"]
                    self.black_selected.trace_remove('write', self.black_trace)
                    self.black_selected.set(1 if black else 0)
                    self.lam_entry.configure(state="disabled" if black else "normal")
                    self.black_trace = self.black_selected.trace_add('write', self.black_set)
                elif field == "temperature":
                    self._entry_set(self.hs_temp_entry, f"{round(float(msg['value']), 3):.3f}")
                elif field == "status":
                    self._entry_set(self.hs_status_entry, msg["value"])
                elif field == "range":
                    mn = round(float(msg["min"]), 5)
                    mx = round(float(msg["max"]), 5)
                    self.model.lam_min = mn
                    self.model.lam_max = mx
                    self._entry_set(self.hs_min_entry, f"{mn:.3f}")
                    self._entry_set(self.hs_max_entry, f"{mx:.3f}")
            else:
                print(f"handler: unhandled module '{module}'")

        elif type == MsgTypes.IMG:
            self.imgwind.img = msg

    def log_message(self, msg):
        self.received_messages.config(state=tk.NORMAL)
        self.received_messages.insert(tk.END, msg + "\n")
        self.received_messages.config(state=tk.DISABLED)
        self.received_messages.see(tk.END)

    def on_closing(self):
        self.model.disconnect()
        self.destroy()


# ----------------------------------------------------------------------
# Image display window
# ----------------------------------------------------------------------

class ImageWindow:
    def __init__(self, master):
        raw = np.random.rand(600, 960).astype(np.float32)
        raw = self._normalize(raw)
        pil_img = Image.fromarray(raw, mode='L')

        self.plot_window = tk.Toplevel(master)
        self.plot_window.title("Image display")
        self.plot_window.geometry("960x600")

        photo = ImageTk.PhotoImage(pil_img)
        self.img_label = tk.Label(self.plot_window, image=photo)
        self.__img = photo
        self.img_label.pack(fill=tk.BOTH, expand=True)

    @property
    def img(self):
        return self.__img

    @img.setter
    def img(self, img):
        photo = ImageTk.PhotoImage(img)
        self.img_label.configure(image=photo)
        self.__img = photo
        self.plot_window.update()

    @staticmethod
    def _normalize(img, alpha=0, beta=255):
        img = img.astype(np.float32)
        mn, mx = np.min(img), np.max(img)
        normalized = (img - mn) / (mx - mn) * (beta - alpha) + alpha
        return np.clip(normalized, alpha, beta).astype(np.uint8)


def main():
    app = Morty()
    app.mainloop()


if __name__ == "__main__":
    main()
