#!/usr/bin/env python3
"""

Uso:
    python elevator_gui-v2.py [pasta_dos_arquivos_C]
"""

import atexit
import ctypes
import glob
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

REQUIRED_C_FILES = [
    "equipments.h",
    "equipments_i.c",
    "buttons.h",
    "buttons_i.c",
    "controller.h",
    "controller_i.c",
    "visors.h",
    "visors_i.c",
    "main.h",
    "main_i.c",
]

BRIDGE_C_SOURCE = r"""
#include <stdint.h>
#include <stdbool.h>

#ifdef _WIN32
#define B_EXPORT __declspec(dllexport)
#else
#define B_EXPORT __attribute__((visibility("default")))
#endif

#include "equipments_i.c"
#include "buttons_i.c"
#include "controller_i.c"
#include "visors_i.c"
#include "main_i.c"

typedef struct {
    int32_t level;
    int32_t direction;
    int32_t broader_direction;
    int32_t door;
    int32_t door_open_time;
    int32_t door_blocked;
    int32_t weight;
    int32_t n_passengers;
    int32_t is_maintenance;
    int32_t maintenance_requested;
    int32_t can_close;

    int32_t state;
    int32_t phase;
    int32_t exception;

    int32_t ext_mode;
    int32_t int_mode;
    int32_t visor_level;
    int32_t visor_dir;

    int32_t max_levels;
    int32_t max_door_open_time;
    int32_t max_weight;
    int32_t max_passengers;

    int32_t req_int[5];
    int32_t req_up[5];
    int32_t req_down[5];

    int32_t pressed_int[5];
    int32_t pressed_up[5];
    int32_t pressed_down[5];

    int32_t ptime_int[5];
    int32_t ptime_up[5];
    int32_t ptime_down[5];

    int32_t led_int[5];
    int32_t led_up[5];
    int32_t led_down[5];

    int32_t btime_int[5];
    int32_t btime_up[5];
    int32_t btime_down[5];

    int32_t has_obj_up;
    int32_t has_obj_down;
    int32_t at_obj_up;
    int32_t at_obj_down;
    int32_t has_above_up;
    int32_t has_below_down;
    int32_t pref_dir;
} ElevatorSnapshot;

B_EXPORT void b_init(void) { main__INITIALISATION(); }
B_EXPORT void b_tick_main(void) { main__TickMain(); }
B_EXPORT void b_tick_visors(void) { main__TickVisors(); }
B_EXPORT void b_tick_buttons(void) { main__TickButtons(); }

B_EXPORT void b_press_level(int32_t num) { main__press_level(num); }
B_EXPORT void b_press_up(int32_t num) { main__press_up(num); }
B_EXPORT void b_press_down(int32_t num) { main__press_down(num); }
B_EXPORT void b_release_level(int32_t num) { main__release_level(num); }
B_EXPORT void b_release_up(int32_t num) { main__release_up(num); }
B_EXPORT void b_release_down(int32_t num) { main__release_down(num); }

B_EXPORT void b_button_open(void) { main__button_open(); }
B_EXPORT void b_button_close(void) { main__button_close(); }
B_EXPORT void b_block_door(void) { main__BlockDoor(); }
B_EXPORT void b_unblock_door(void) { main__UnblockDoor(); }
B_EXPORT void b_add_passenger(int32_t weighs) { main__AddPassenger(weighs); }
B_EXPORT void b_remove_passenger(int32_t weighs) { main__RemovePassenger(weighs); }
B_EXPORT void b_toggle_maintenance(void) { main__ToggleMaintenanceKey(); }

B_EXPORT void b_get_snapshot(ElevatorSnapshot *s) {
    int32_t lv = 1;
    equipments__Direction dir = equipments__kStopped;
    equipments__Direction bdir = equipments__kStopped;
    equipments__DoorState dr = equipments__kClosed;
    int32_t dtime = 0;
    bool dblk = false;
    int32_t wt = 0;
    int32_t np = 0;
    bool is_m = false;
    bool m_req = false;
    bool can_c = false;
    controller__MainState st = controller__kNoObjective;

    bool hu = false, hd = false, au = false, ad = false, abu = false, bld = false;
    equipments__Direction pdir = equipments__kStopped;

    equipments__GetLevel(&lv);
    equipments__GetDirection(&dir);
    controller__GetBroaderDirection(&bdir);
    equipments__GetDoor(&dr);
    equipments__GetDoorOpenTime(&dtime);
    equipments__GetDoorBlocked(&dblk);
    equipments__GetWeight(&wt);
    equipments__GetNPassengers(&np);
    equipments__GetIsMaintenance(&is_m);
    equipments__GetMaintenanceRequested(&m_req);
    equipments__CanClose(&can_c);
    controller__GetState(&st);

    buttons__has_objective_up(&hu);
    buttons__has_objective_down(&hd);
    buttons__at_objective_up(&au);
    buttons__at_objective_down(&ad);
    buttons__has_objective_above_up(&abu);
    buttons__has_objective_below_down(&bld);
    buttons__preferred_direction(&pdir);

    s->level = lv;
    s->direction = (int32_t)dir;
    s->broader_direction = (int32_t)bdir;
    s->door = (int32_t)dr;
    s->door_open_time = dtime;
    s->door_blocked = dblk ? 1 : 0;
    s->weight = wt;
    s->n_passengers = np;
    s->is_maintenance = is_m ? 1 : 0;
    s->maintenance_requested = m_req ? 1 : 0;
    s->can_close = can_c ? 1 : 0;

    s->state = (int32_t)st;
    s->phase = (int32_t)main__phase;
    s->exception = main__exception ? 1 : 0;

    s->ext_mode = (int32_t)visors__ext_mode;
    s->int_mode = (int32_t)visors__int_mode;
    s->visor_level = visors__visor_level;
    s->visor_dir = visors__visor_dir;

    s->max_levels = equipments__kNLevels;
    s->max_door_open_time = equipments__kMaxDoorOpenTime;
    s->max_weight = equipments__kMaxWeight;
    s->max_passengers = equipments__kMaxPassengers;

    for (int i = 0; i < 5; i++) {
        s->req_int[i] = buttons__c_requests[i] ? 1 : 0;
        s->req_up[i] = buttons__c_up_requests[i] ? 1 : 0;
        s->req_down[i] = buttons__c_down_requests[i] ? 1 : 0;

        s->pressed_int[i] = buttons__c_pressed_internal[i] ? 1 : 0;
        s->pressed_up[i] = buttons__c_pressed_up[i] ? 1 : 0;
        s->pressed_down[i] = buttons__c_pressed_down[i] ? 1 : 0;

        s->ptime_int[i] = buttons__c_press_time_internal[i];
        s->ptime_up[i] = buttons__c_press_time_up[i];
        s->ptime_down[i] = buttons__c_press_time_down[i];

        s->led_int[i] = (int32_t)buttons__c_leds_internal[i];
        s->led_up[i] = (int32_t)buttons__c_leds_up[i];
        s->led_down[i] = (int32_t)buttons__c_leds_down[i];

        s->btime_int[i] = buttons__c_blink_time_internal[i];
        s->btime_up[i] = buttons__c_blink_time_up[i];
        s->btime_down[i] = buttons__c_blink_time_down[i];
    }

    s->has_obj_up = hu ? 1 : 0;
    s->has_obj_down = hd ? 1 : 0;
    s->at_obj_up = au ? 1 : 0;
    s->at_obj_down = ad ? 1 : 0;
    s->has_above_up = abu ? 1 : 0;
    s->has_below_down = bld ? 1 : 0;
    s->pref_dir = (int32_t)pdir;
}
"""

DOOR_OPEN = 0
DOOR_CLOSED = 1

DIR_UP = 0
DIR_DOWN = 1
DIR_STOPPED = 2

LED_ON = 0
LED_OFF = 1
LED_BLINK = 2

STATE_NO_OBJECTIVE = 0
STATE_MAINTENANCE = 1
STATE_WORKING = 2
STATE_CLOSING = 3
STATE_OPENING = 4

PHASE_MAIN = 0
PHASE_VISORS = 1
PHASE_BUTTONS = 2

DISP_NORMAL = 0
DISP_BROKEN = 1
DISP_MAINTENANCE = 2
DISP_OVERWEIGHT = 3

STATE_LABELS = {
    STATE_NO_OBJECTIVE: "Ocioso",
    STATE_MAINTENANCE: "Manutenção",
    STATE_WORKING: "Em movimento",
    STATE_CLOSING: "Fechando",
    STATE_OPENING: "Abrindo",
}

STATE_COLORS = {
    STATE_NO_OBJECTIVE: "#475569",
    STATE_MAINTENANCE: "#d97706",
    STATE_WORKING: "#16a34a",
    STATE_CLOSING: "#0284c7",
    STATE_OPENING: "#7c3aed",
}

DIR_LABELS = {
    DIR_UP: "▲ Subindo",
    DIR_DOWN: "▼ Descendo",
    DIR_STOPPED: "Parado",
}

DISP_STYLES = {
    DISP_NORMAL: ("Normal", "#22c55e", "#052e16"),
    DISP_BROKEN: ("Porta quebrada", "#ef4444", "#450a0a"),
    DISP_MAINTENANCE: ("Manutenção", "#f59e0b", "#451a03"),
    DISP_OVERWEIGHT: ("Sobrepeso", "#f97316", "#431407"),
}


class ElevatorSnapshot(ctypes.Structure):
    _fields_ = [
        ("level", ctypes.c_int32),
        ("direction", ctypes.c_int32),
        ("broader_direction", ctypes.c_int32),
        ("door", ctypes.c_int32),
        ("door_open_time", ctypes.c_int32),
        ("door_blocked", ctypes.c_int32),
        ("weight", ctypes.c_int32),
        ("n_passengers", ctypes.c_int32),
        ("is_maintenance", ctypes.c_int32),
        ("maintenance_requested", ctypes.c_int32),
        ("can_close", ctypes.c_int32),
        ("state", ctypes.c_int32),
        ("phase", ctypes.c_int32),
        ("exception", ctypes.c_int32),
        ("ext_mode", ctypes.c_int32),
        ("int_mode", ctypes.c_int32),
        ("visor_level", ctypes.c_int32),
        ("visor_dir", ctypes.c_int32),
        ("max_levels", ctypes.c_int32),
        ("max_door_open_time", ctypes.c_int32),
        ("max_weight", ctypes.c_int32),
        ("max_passengers", ctypes.c_int32),
        ("req_int", ctypes.c_int32 * 5),
        ("req_up", ctypes.c_int32 * 5),
        ("req_down", ctypes.c_int32 * 5),
        ("pressed_int", ctypes.c_int32 * 5),
        ("pressed_up", ctypes.c_int32 * 5),
        ("pressed_down", ctypes.c_int32 * 5),
        ("ptime_int", ctypes.c_int32 * 5),
        ("ptime_up", ctypes.c_int32 * 5),
        ("ptime_down", ctypes.c_int32 * 5),
        ("led_int", ctypes.c_int32 * 5),
        ("led_up", ctypes.c_int32 * 5),
        ("led_down", ctypes.c_int32 * 5),
        ("btime_int", ctypes.c_int32 * 5),
        ("btime_up", ctypes.c_int32 * 5),
        ("btime_down", ctypes.c_int32 * 5),
        ("has_obj_up", ctypes.c_int32),
        ("has_obj_down", ctypes.c_int32),
        ("at_obj_up", ctypes.c_int32),
        ("at_obj_down", ctypes.c_int32),
        ("has_above_up", ctypes.c_int32),
        ("has_below_down", ctypes.c_int32),
        ("pref_dir", ctypes.c_int32),
    ]


def find_c_compiler():
    for name in ("gcc", "clang", "cc", "x86_64-w64-mingw32-gcc", "cl"):
        found = shutil.which(name)
        if found:
            return found

    if platform.system() == "Windows":
        candidates = [
            r"C:\msys64\ucrt64\bin\gcc.exe",
            r"C:\msys64\mingw64\bin\gcc.exe",
            r"C:\msys64\clang64\bin\clang.exe",
            r"C:\MinGW\bin\gcc.exe",
            r"C:\TDM-GCC-64\bin\gcc.exe",
        ]
        candidates.extend(glob.glob(r"C:\Program Files*\*\*\bin\gcc.exe"))
        for path in candidates:
            if os.path.isfile(path):
                return path
    return None


def has_all_c_files(directory: Path) -> bool:
    return all((directory / fname).is_file() for fname in REQUIRED_C_FILES)


class ElevatorBRuntime:
    def __init__(self, src_dir: Path):
        self.src_dir = Path(src_dir).resolve()
        missing = [f for f in REQUIRED_C_FILES if not (self.src_dir / f).is_file()]
        if missing:
            raise FileNotFoundError(
                f"Arquivos C/H nao encontrados em {self.src_dir}:\n" + ", ".join(missing)
            )

        compiler = find_c_compiler()
        if not compiler:
            raise RuntimeError(
                "Nenhum compilador C (gcc, clang, cc ou cl) encontrado no PATH."
            )

        self.compiler = compiler
        self._tmpdir = Path(tempfile.mkdtemp(prefix="elevator_b_gui_"))
        atexit.register(self._cleanup)

        bridge_c = self._tmpdir / "_elevator_b_bridge.c"
        bridge_c.write_text(BRIDGE_C_SOURCE, encoding="utf-8")

        sys_name = platform.system()
        if sys_name == "Windows":
            lib_name = "elevator_b_bridge.dll"
        elif sys_name == "Darwin":
            lib_name = "libelevator_b_bridge.dylib"
        else:
            lib_name = "libelevator_b_bridge.so"
        lib_path = self._tmpdir / lib_name

        if Path(compiler).stem.lower() == "cl":
            cmd = [
                compiler,
                "/nologo",
                "/LD",
                "/O2",
                f"/I{self.src_dir}",
                str(bridge_c),
                f"/Fe:{lib_path}",
            ]
        else:
            cmd = [compiler, "-shared", "-O2"]
            if sys_name != "Windows":
                cmd.append("-fPIC")
            cmd.extend([f"-I{self.src_dir}", str(bridge_c), "-o", str(lib_path)])

        proc = subprocess.run(cmd, cwd=str(self._tmpdir), capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(
                f"Erro na compilacao:\n{' '.join(cmd)}\n\n{proc.stdout}\n{proc.stderr}"
            )

        self.lib = ctypes.CDLL(str(lib_path))
        self._configure_signatures()
        self.init()

    def _cleanup(self):
        shutil.rmtree(self._tmpdir, ignore_errors=True)

    def _configure_signatures(self):
        for fn in (
            "b_init",
            "b_tick_main",
            "b_tick_visors",
            "b_tick_buttons",
            "b_button_open",
            "b_button_close",
            "b_block_door",
            "b_unblock_door",
            "b_toggle_maintenance",
        ):
            f = getattr(self.lib, fn)
            f.argtypes = []
            f.restype = None

        for fn in (
            "b_press_level",
            "b_press_up",
            "b_press_down",
            "b_release_level",
            "b_release_up",
            "b_release_down",
            "b_add_passenger",
            "b_remove_passenger",
        ):
            f = getattr(self.lib, fn)
            f.argtypes = [ctypes.c_int32]
            f.restype = None

        self.lib.b_get_snapshot.argtypes = [ctypes.POINTER(ElevatorSnapshot)]
        self.lib.b_get_snapshot.restype = None

    def snapshot(self) -> ElevatorSnapshot:
        snap = ElevatorSnapshot()
        self.lib.b_get_snapshot(ctypes.byref(snap))
        return snap

    def init(self): self.lib.b_init()
    def tick_main(self): self.lib.b_tick_main()
    def tick_visors(self): self.lib.b_tick_visors()
    def tick_buttons(self): self.lib.b_tick_buttons()
    def press_level(self, num: int): self.lib.b_press_level(num)
    def press_up(self, num: int): self.lib.b_press_up(num)
    def press_down(self, num: int): self.lib.b_press_down(num)
    def release_level(self, num: int): self.lib.b_release_level(num)
    def release_up(self, num: int): self.lib.b_release_up(num)
    def release_down(self, num: int): self.lib.b_release_down(num)
    def button_open(self): self.lib.b_button_open()
    def button_close(self): self.lib.b_button_close()
    def block_door(self): self.lib.b_block_door()
    def unblock_door(self): self.lib.b_unblock_door()
    def add_passenger(self, weighs: int): self.lib.b_add_passenger(weighs)
    def remove_passenger(self, weighs: int): self.lib.b_remove_passenger(weighs)
    def toggle_maintenance(self): self.lib.b_toggle_maintenance()


BG_DARK = "#111827"
BG_CARD = "#1f2937"
BG_PANEL = "#0b1120"
BORDER = "#374151"
FG_TEXT = "#f3f4f6"
FG_MUTED = "#9ca3af"
ACCENT = "#38bdf8"


class ElevatorGUI:
    def __init__(self, root: tk.Tk, runtime: ElevatorBRuntime):
        self.root = root
        self.rt = runtime
        self.root.title("Elevador")
        self.root.configure(bg=BG_DARK)
        self.root.geometry("1180x740")
        self.root.minsize(980, 640)

        self.running = False
        self.run_mode = tk.StringVar(value="cycle")
        self.speed_ms = tk.IntVar(value=550)
        self.blink_on = True
        self.cycle_count = 0
        self.passenger_stack = []

        self.anim_level = 1.0
        self.anim_door_open = 0.0

        self.hall_up_btns = {}
        self.hall_down_btns = {}
        self.cabin_btns = {}

        self._build_ui()
        self.log("Sistema inicializado.")
        self.refresh_all()
        self._animation_loop()
        self._blink_loop()

    def _build_ui(self):
        top = tk.Frame(self.root, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER)
        top.pack(fill="x", padx=10, pady=(10, 6))

        tk.Label(
            top,
            text="Elevador",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 12, "bold"),
            padx=12,
            pady=8,
        ).pack(side="left")

        phase_box = tk.Frame(top, bg=BG_CARD)
        phase_box.pack(side="left", padx=12, pady=6)

        self.phase_labels = {}
        for p_id, p_name in ((PHASE_MAIN, "Main"), (PHASE_VISORS, "Visores"), (PHASE_BUTTONS, "Botões")):
            lbl = tk.Label(
                phase_box,
                text=p_name,
                bg=BG_DARK,
                fg=FG_MUTED,
                font=("Segoe UI", 8, "bold"),
                padx=8,
                pady=3,
                relief="flat",
            )
            lbl.pack(side="left", padx=2)
            self.phase_labels[p_id] = lbl

        self.lbl_cycles = tk.Label(
            phase_box,
            text="Ciclo 0",
            bg=BG_CARD,
            fg=FG_MUTED,
            font=("Consolas", 9),
            padx=10,
        )
        self.lbl_cycles.pack(side="left")

        ctrl_box = tk.Frame(top, bg=BG_CARD)
        ctrl_box.pack(side="right", padx=10, pady=6)

        self.btn_play = tk.Button(
            ctrl_box,
            text="Auto",
            command=self.toggle_auto,
            bg="#16a34a",
            fg="white",
            activebackground="#15803d",
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self.btn_play.pack(side="left", padx=3)

        tk.Button(
            ctrl_box,
            text="1 Ciclo",
            command=self.step_full_cycle,
            bg="#0284c7",
            fg="white",
            activebackground="#0369a1",
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=3)

        tk.Button(
            ctrl_box,
            text="1 Fase",
            command=self.step_single_phase,
            bg="#475569",
            fg="white",
            activebackground="#334155",
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=3)

        tk.Button(
            ctrl_box,
            text="Reset",
            command=self.reset_system,
            bg="#b91c1c",
            fg="white",
            activebackground="#991b1b",
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="left", padx=3)

        subbar = tk.Frame(self.root, bg=BG_DARK)
        subbar.pack(fill="x", padx=12, pady=(0, 6))

        for val, text in (("cycle", "Ciclo completo"), ("phase", "Por fase")):
            tk.Radiobutton(
                subbar,
                text=text,
                variable=self.run_mode,
                value=val,
                bg=BG_DARK,
                fg=FG_TEXT,
                selectcolor=BG_CARD,
                activebackground=BG_DARK,
                activeforeground=FG_TEXT,
                font=("Segoe UI", 8),
            ).pack(side="left", padx=(0, 8))

        tk.Label(
            subbar,
            text="Intervalo (ms):",
            bg=BG_DARK,
            fg=FG_MUTED,
            font=("Segoe UI", 8),
        ).pack(side="left", padx=(12, 4))

        tk.Scale(
            subbar,
            from_=150,
            to=1500,
            resolution=50,
            orient="horizontal",
            variable=self.speed_ms,
            bg=BG_DARK,
            fg=FG_TEXT,
            troughcolor=BG_CARD,
            highlightthickness=0,
            length=140,
            showvalue=True,
            font=("Consolas", 8),
        ).pack(side="left")

        main_area = tk.Frame(self.root, bg=BG_DARK)
        main_area.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        main_area.columnconfigure(0, weight=5, uniform="col")
        main_area.columnconfigure(1, weight=4, uniform="col")
        main_area.columnconfigure(2, weight=4, uniform="col")
        main_area.rowconfigure(0, weight=1)

        self._build_col_shaft(main_area)
        self._build_col_cabin_and_visors(main_area)
        self._build_col_controls_and_status(main_area)

    def _make_card(self, parent, title: str):
        card = tk.Frame(parent, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER)
        hdr = tk.Frame(card, bg="#18212f")
        hdr.pack(fill="x")
        tk.Label(
            hdr,
            text=title,
            bg="#18212f",
            fg=FG_TEXT,
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=5,
        ).pack(side="left")
        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", expand=True, padx=10, pady=8)
        return card, body

    def _build_col_shaft(self, parent):
        card, body = self._make_card(parent, "Poço & Chamadas")
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(body, bg=BG_PANEL, highlightthickness=1, highlightbackground=BORDER)
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.canvas.bind("<Configure>", lambda e: self._draw_shaft(self.rt.snapshot()))

        hall_frame = tk.Frame(body, bg=BG_CARD)
        hall_frame.grid(row=0, column=1, sticky="nsew")
        for idx in range(5):
            hall_frame.rowconfigure(idx, weight=1)
        hall_frame.columnconfigure(0, weight=1)

        for row_idx, floor in enumerate(range(5, 0, -1)):
            fbox = tk.Frame(
                hall_frame,
                bg=BG_DARK,
                highlightthickness=1,
                highlightbackground=BORDER,
                padx=6,
                pady=4,
            )
            fbox.grid(row=row_idx, column=0, sticky="nsew", pady=3)

            tk.Label(
                fbox,
                text=str(floor),
                bg=BG_DARK,
                fg=FG_MUTED,
                font=("Consolas", 10, "bold"),
            ).pack(anchor="w")

            btn_row = tk.Frame(fbox, bg=BG_DARK)
            btn_row.pack(fill="both", expand=True, pady=(3, 0))

            if floor <= 4:
                b_up = tk.Button(
                    btn_row,
                    text="▲",
                    command=lambda f=floor: self.on_call_toggle("UP", f),
                    font=("Segoe UI", 10, "bold"),
                    width=5,
                    relief="raised",
                    bd=2,
                    cursor="hand2",
                )
                b_up.pack(side="left", expand=True, fill="both", padx=2)
                self.hall_up_btns[floor] = b_up
            else:
                tk.Frame(btn_row, bg=BG_DARK).pack(side="left", expand=True, fill="both", padx=2)

            if floor >= 2:
                b_dn = tk.Button(
                    btn_row,
                    text="▼",
                    command=lambda f=floor: self.on_call_toggle("DOWN", f),
                    font=("Segoe UI", 10, "bold"),
                    width=5,
                    relief="raised",
                    bd=2,
                    cursor="hand2",
                )
                b_dn.pack(side="left", expand=True, fill="both", padx=2)
                self.hall_down_btns[floor] = b_dn
            else:
                tk.Frame(btn_row, bg=BG_DARK).pack(side="left", expand=True, fill="both", padx=2)

    def _build_col_cabin_and_visors(self, parent):
        col = tk.Frame(parent, bg=BG_DARK)
        col.grid(row=0, column=1, sticky="nsew", padx=5)
        col.rowconfigure(0, weight=0)
        col.rowconfigure(1, weight=1)
        col.columnconfigure(0, weight=1)

        vcard, vbody = self._make_card(col, "Visores")
        vcard.grid(row=0, column=0, sticky="nsew", pady=(0, 8))

        tk.Label(vbody, text="Visor externo", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8)).pack(anchor="w")
        self.ext_visor_box = tk.Frame(
            vbody,
            bg="#020617",
            highlightthickness=2,
            highlightbackground="#22c55e",
            padx=10,
            pady=6,
        )
        self.ext_visor_box.pack(fill="x", pady=(2, 8))

        self.lbl_ext_num = tk.Label(
            self.ext_visor_box,
            text="1  ■",
            bg="#020617",
            fg="#22c55e",
            font=("Consolas", 20, "bold"),
        )
        self.lbl_ext_num.pack(side="left")

        self.lbl_ext_mode = tk.Label(
            self.ext_visor_box,
            text="Normal",
            bg="#052e16",
            fg="#22c55e",
            font=("Consolas", 9, "bold"),
            padx=8,
            pady=3,
        )
        self.lbl_ext_mode.pack(side="right")

        tk.Label(vbody, text="Visor interno", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8)).pack(anchor="w")
        self.int_visor_box = tk.Frame(
            vbody,
            bg="#020617",
            highlightthickness=2,
            highlightbackground="#22c55e",
            padx=10,
            pady=6,
        )
        self.int_visor_box.pack(fill="x", pady=(2, 8))

        self.lbl_int_num = tk.Label(
            self.int_visor_box,
            text="1  ■",
            bg="#020617",
            fg="#22c55e",
            font=("Consolas", 20, "bold"),
        )
        self.lbl_int_num.pack(side="left")

        self.lbl_int_mode = tk.Label(
            self.int_visor_box,
            text="Normal",
            bg="#052e16",
            fg="#22c55e",
            font=("Consolas", 9, "bold"),
            padx=8,
            pady=3,
        )
        self.lbl_int_mode.pack(side="right")

        meters = tk.Frame(vbody, bg=BG_CARD)
        meters.pack(fill="x", pady=(2, 0))
        meters.columnconfigure(1, weight=1)

        self.lbl_weight_val, self.bar_weight = self._make_meter(meters, 0, "Peso:")
        self.lbl_pass_val, self.bar_pass = self._make_meter(meters, 1, "Passageiros:")
        self.lbl_dtime_val, self.bar_dtime = self._make_meter(meters, 2, "Porta aberta:")

        pcard, pbody = self._make_card(col, "Cabine")
        pcard.grid(row=1, column=0, sticky="nsew")

        grid_btns = tk.Frame(pbody, bg=BG_CARD)
        grid_btns.pack(fill="both", expand=True)
        for c in range(2):
            grid_btns.columnconfigure(c, weight=1)
        for r in range(3):
            grid_btns.rowconfigure(r, weight=1)

        for floor, r, c, span in ((5, 0, 0, 1), (4, 0, 1, 1), (3, 1, 0, 1), (2, 1, 1, 1), (1, 2, 0, 2)):
            btn = tk.Button(
                grid_btns,
                text=str(floor),
                command=lambda f=floor: self.on_call_toggle("INTERNAL", f),
                font=("Consolas", 13, "bold"),
                relief="raised",
                bd=2,
                cursor="hand2",
                pady=6,
            )
            btn.grid(row=r, column=c, columnspan=span, sticky="nsew", padx=4, pady=4)
            self.cabin_btns[floor] = btn

        door_row = tk.Frame(pbody, bg=BG_CARD)
        door_row.pack(fill="x", pady=(8, 0))
        door_row.columnconfigure(0, weight=1)
        door_row.columnconfigure(1, weight=1)

        self.btn_open_door = tk.Button(
            door_row,
            text="◄ ►  Abrir",
            command=self.on_button_open,
            bg="#0284c7",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        )
        self.btn_open_door.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.btn_close_door = tk.Button(
            door_row,
            text="► ◄  Fechar",
            command=self.on_button_close,
            bg="#0f766e",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        )
        self.btn_close_door.grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def _make_meter(self, parent, row, label):
        tk.Label(parent, text=label, bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 8)).grid(
            row=row, column=0, sticky="w", pady=2
        )
        bar_canvas = tk.Canvas(parent, height=13, bg=BG_DARK, highlightthickness=1, highlightbackground=BORDER)
        bar_canvas.grid(row=row, column=1, sticky="ew", padx=6, pady=2)
        val_lbl = tk.Label(
            parent, text="0 / 5", bg=BG_CARD, fg=FG_TEXT, font=("Consolas", 8, "bold"), width=6, anchor="e"
        )
        val_lbl.grid(row=row, column=2, sticky="e", pady=2)
        return val_lbl, bar_canvas

    def _build_col_controls_and_status(self, parent):
        col = tk.Frame(parent, bg=BG_DARK)
        col.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
        col.rowconfigure(0, weight=0)
        col.rowconfigure(1, weight=0)
        col.rowconfigure(2, weight=1)
        col.columnconfigure(0, weight=1)

        ecard, ebody = self._make_card(col, "Equipamentos")
        ecard.grid(row=0, column=0, sticky="nsew", pady=(0, 8))

        prow = tk.Frame(ebody, bg=BG_CARD)
        prow.pack(fill="x", pady=(0, 8))
        tk.Label(prow, text="Peso:", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 8)).pack(side="left")
        self.spin_weight = tk.Spinbox(
            prow,
            from_=0,
            to=10,
            width=4,
            font=("Consolas", 10, "bold"),
            bg=BG_DARK,
            fg=FG_TEXT,
            buttonbackground="#374151",
            insertbackground=FG_TEXT,
        )
        self.spin_weight.delete(0, "end")
        self.spin_weight.insert(0, "1")
        self.spin_weight.pack(side="left", padx=6)

        self.btn_add_pass = tk.Button(
            prow,
            text="+ Entrar",
            command=self.on_add_passenger,
            bg="#16a34a",
            fg="white",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self.btn_add_pass.pack(side="left", padx=3)

        self.btn_rem_pass = tk.Button(
            prow,
            text="- Sair",
            command=self.on_remove_passenger,
            bg="#dc2626",
            fg="white",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=9,
            pady=4,
            cursor="hand2",
        )
        self.btn_rem_pass.pack(side="left", padx=3)

        srow = tk.Frame(ebody, bg=BG_CARD)
        srow.pack(fill="x")
        srow.columnconfigure(0, weight=1)
        srow.columnconfigure(1, weight=1)

        self.btn_block = tk.Button(
            srow,
            text="Bloquear porta",
            command=self.on_toggle_block_door,
            bg="#475569",
            fg="white",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        )
        self.btn_block.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.btn_maint = tk.Button(
            srow,
            text="Manutenção: OFF",
            command=self.on_toggle_maintenance,
            bg="#475569",
            fg="white",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        )
        self.btn_maint.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        scard, sbody = self._make_card(col, "Estado")
        scard.grid(row=1, column=0, sticky="nsew", pady=(0, 8))

        self.lbl_state_pill = tk.Label(
            sbody,
            text="Ocioso",
            bg="#475569",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            pady=5,
        )
        self.lbl_state_pill.pack(fill="x", pady=(0, 6))

        info_grid = tk.Frame(sbody, bg=BG_CARD)
        info_grid.pack(fill="x")
        info_grid.columnconfigure(1, weight=1)

        self.info_vars = {}
        fields = [
            ("level", "Andar:"),
            ("direction", "Motor:"),
            ("broader_dir", "Rota:"),
            ("door", "Porta:"),
            ("door_blocked", "Bloqueada:"),
            ("maint", "Manutenção:"),
            ("can_close", "Pode fechar:"),
            ("objectives", "Chamadas:"),
            ("exception", "Exceção:"),
        ]
        for r, (key, label) in enumerate(fields):
            tk.Label(info_grid, text=label, bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8)).grid(
                row=r, column=0, sticky="w", pady=1
            )
            lbl = tk.Label(info_grid, text="-", bg=BG_CARD, fg=FG_TEXT, font=("Consolas", 8, "bold"), anchor="w")
            lbl.grid(row=r, column=1, sticky="w", padx=(8, 0), pady=1)
            self.info_vars[key] = lbl

        lcard, lbody = self._make_card(col, "Log")
        lcard.grid(row=2, column=0, sticky="nsew")

        log_frame = tk.Frame(lbody, bg=BG_PANEL)
        log_frame.pack(fill="both", expand=True)

        scroll = tk.Scrollbar(log_frame)
        scroll.pack(side="right", fill="y")

        self.txt_log = tk.Text(
            log_frame,
            bg=BG_PANEL,
            fg="#cbd5e1",
            font=("Consolas", 8),
            wrap="word",
            height=8,
            bd=0,
            yscrollcommand=scroll.set,
            state="disabled",
        )
        self.txt_log.pack(fill="both", expand=True, padx=4, pady=4)
        scroll.config(command=self.txt_log.yview)

        tk.Button(
            lbody,
            text="Limpar",
            command=self.clear_log,
            bg="#374151",
            fg=FG_TEXT,
            font=("Segoe UI", 8),
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
        ).pack(anchor="e", pady=(4, 0))

    def log(self, msg: str):
        self.txt_log.config(state="normal")
        self.txt_log.insert("end", f"{msg}\n")
        self.txt_log.see("end")
        self.txt_log.config(state="disabled")

    def clear_log(self):
        self.txt_log.config(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.config(state="disabled")

    def on_call_toggle(self, kind: str, floor: int):
        snap = self.rt.snapshot()
        idx = floor - 1
        if kind == "INTERNAL":
            if snap.pressed_int[idx]:
                self.rt.release_level(floor)
                self.log(f"Soltou {floor}")
            else:
                self.rt.press_level(floor)
                self.log(f"Apertou {floor}")
        elif kind == "UP":
            if snap.pressed_up[idx]:
                self.rt.release_up(floor)
                self.log(f"Soltou ▲ {floor}")
            else:
                self.rt.press_up(floor)
                self.log(f"Apertou ▲ {floor}")
        elif kind == "DOWN":
            if snap.pressed_down[idx]:
                self.rt.release_down(floor)
                self.log(f"Soltou ▼ {floor}")
            else:
                self.rt.press_down(floor)
                self.log(f"Apertou ▼ {floor}")
        self.refresh_all()

    def on_button_open(self):
        snap = self.rt.snapshot()
        if (
            snap.direction == DIR_STOPPED
            and snap.is_maintenance == 0
            and snap.door == DOOR_CLOSED
            and snap.state != STATE_OPENING
        ):
            self.rt.button_open()
            self.log("Abrir porta")
            self.refresh_all()

    def on_button_close(self):
        snap = self.rt.snapshot()
        if snap.direction == DIR_STOPPED and snap.is_maintenance == 0 and snap.door == DOOR_OPEN:
            self.rt.button_close()
            after = self.rt.snapshot()
            self.log("Fechar porta" if after.door == DOOR_CLOSED else "Fechar porta (bloqueado)")
            self.refresh_all()

    def on_add_passenger(self):
        snap = self.rt.snapshot()
        if snap.direction != DIR_STOPPED or snap.door != DOOR_OPEN:
            return
        try:
            w = max(0, int(self.spin_weight.get()))
        except ValueError:
            w = 1
        self.rt.add_passenger(w)
        self.passenger_stack.append(w)
        self.log(f"+ Passageiro (peso {w})")
        self.refresh_all()

    def on_remove_passenger(self):
        snap = self.rt.snapshot()
        if snap.direction != DIR_STOPPED or snap.door != DOOR_OPEN or snap.n_passengers <= 0:
            return
        try:
            w = max(0, int(self.spin_weight.get()))
        except ValueError:
            w = 1
        if w > snap.weight:
            if self.passenger_stack and self.passenger_stack[-1] <= snap.weight:
                w = self.passenger_stack.pop()
            else:
                w = snap.weight
        else:
            if w in self.passenger_stack:
                self.passenger_stack.remove(w)
        self.rt.remove_passenger(w)
        self.log(f"- Passageiro (peso {w})")
        self.refresh_all()

    def on_toggle_block_door(self):
        snap = self.rt.snapshot()
        if snap.door != DOOR_OPEN:
            return
        if snap.door_blocked:
            self.rt.unblock_door()
            self.log("Porta desbloqueada")
        else:
            self.rt.block_door()
            self.log("Porta bloqueada")
        self.refresh_all()

    def on_toggle_maintenance(self):
        self.rt.toggle_maintenance()
        snap = self.rt.snapshot()
        self.log(f"Chave manutenção: {'ON' if snap.maintenance_requested else 'OFF'}")
        self.refresh_all()

    def step_single_phase(self):
        snap = self.rt.snapshot()
        if snap.phase == PHASE_MAIN:
            prev_st, prev_lv = snap.state, snap.level
            self.rt.tick_main()
            after = self.rt.snapshot()
            self.log(f"Main: {STATE_LABELS[prev_st]} ({prev_lv}) → {STATE_LABELS[after.state]} ({after.level})")
        elif snap.phase == PHASE_VISORS:
            self.rt.tick_visors()
            self.log("Visores atualizados")
        elif snap.phase == PHASE_BUTTONS:
            self.rt.tick_buttons()
            self.cycle_count += 1
            self.log(f"Botões atualizados (ciclo {self.cycle_count})")
        self.refresh_all()

    def step_full_cycle(self):
        snap = self.rt.snapshot()
        prev_st, prev_lv = snap.state, snap.level
        if snap.phase == PHASE_MAIN:
            self.rt.tick_main()
            snap = self.rt.snapshot()
        if snap.phase == PHASE_VISORS:
            self.rt.tick_visors()
            snap = self.rt.snapshot()
        if snap.phase == PHASE_BUTTONS:
            self.rt.tick_buttons()
            self.cycle_count += 1
        after = self.rt.snapshot()
        self.log(
            f"Ciclo {self.cycle_count}: {STATE_LABELS[prev_st]} ({prev_lv}) → "
            f"{STATE_LABELS[after.state]} ({after.level})"
        )
        self.refresh_all()

    def toggle_auto(self):
        self.running = not self.running
        if self.running:
            self.btn_play.config(text="Pausar", bg="#eab308", fg="#111827")
            self._auto_tick()
        else:
            self.btn_play.config(text="Auto", bg="#16a34a", fg="white")

    def _auto_tick(self):
        if not self.running:
            return
        if self.run_mode.get() == "cycle":
            self.step_full_cycle()
        else:
            self.step_single_phase()
        self.root.after(self.speed_ms.get(), self._auto_tick)

    def reset_system(self):
        if self.running:
            self.toggle_auto()
        self.rt.init()
        self.cycle_count = 0
        self.passenger_stack.clear()
        self.anim_level = 1.0
        self.anim_door_open = 0.0
        self.log("Reset.")
        self.refresh_all()


    def _style_call_button(self, btn: tk.Button, base_text: str, led: int, pressed: int, ptime: int):
        if led == LED_BLINK:
            bg = "#06b6d4" if self.blink_on else "#f59e0b"
            fg = "#111827"
        elif led == LED_ON:
            bg = "#f59e0b"
            fg = "#111827"
        else:
            bg = "#374151"
            fg = "#e5e7eb"

        label = f"{base_text}  ({ptime}/3)" if pressed else base_text
        relief = "sunken" if pressed else "raised"
        btn.config(
            text=label,
            bg=bg,
            fg=fg,
            activebackground=bg,
            activeforeground=fg,
            relief=relief,
            highlightthickness=2 if pressed else 0,
            highlightbackground="#ef4444" if pressed else bg,
        )

    def _update_meter(self, canvas: tk.Canvas, label: tk.Label, val: int, max_val: int):
        label.config(text=f"{val} / {max_val}")
        canvas.update_idletasks()
        w = max(canvas.winfo_width(), 90)
        h = max(canvas.winfo_height(), 13)
        canvas.delete("all")
        ratio = min(1.0, val / max(1, max_val))
        if val > max_val:
            color = "#ef4444"
            label.config(fg="#ef4444")
        elif val == max_val:
            color = "#f59e0b"
            label.config(fg="#f59e0b")
        else:
            color = "#22c55e"
            label.config(fg=FG_TEXT)
        if ratio > 0:
            canvas.create_rectangle(1, 1, int((w - 2) * ratio), h - 1, fill=color, outline="")

    def refresh_all(self):
        snap = self.rt.snapshot()

        for p_id, lbl in self.phase_labels.items():
            if snap.phase == p_id:
                lbl.config(bg="#0284c7", fg="white")
            else:
                lbl.config(bg=BG_DARK, fg=FG_MUTED)
        self.lbl_cycles.config(text=f"Ciclo {self.cycle_count}")

        for floor, btn in self.hall_up_btns.items():
            i = floor - 1
            self._style_call_button(btn, "▲", snap.led_up[i], snap.pressed_up[i], snap.ptime_up[i])
        for floor, btn in self.hall_down_btns.items():
            i = floor - 1
            self._style_call_button(btn, "▼", snap.led_down[i], snap.pressed_down[i], snap.ptime_down[i])
        for floor, btn in self.cabin_btns.items():
            i = floor - 1
            self._style_call_button(btn, str(floor), snap.led_int[i], snap.pressed_int[i], snap.ptime_int[i])

        arrow = "▲" if snap.visor_dir > 0 else ("▼" if snap.visor_dir < 0 else "■")
        ext_txt, ext_fg, ext_bg = DISP_STYLES.get(snap.ext_mode, ("?", FG_TEXT, BG_PANEL))
        self.lbl_ext_num.config(text=f"{snap.visor_level}  {arrow}", fg=ext_fg)
        self.lbl_ext_mode.config(text=ext_txt, fg=ext_fg, bg=ext_bg)
        self.ext_visor_box.config(highlightbackground=ext_fg)

        int_txt, int_fg, int_bg = DISP_STYLES.get(snap.int_mode, ("?", FG_TEXT, BG_PANEL))
        self.lbl_int_num.config(text=f"{snap.visor_level}  {arrow}", fg=int_fg)
        self.lbl_int_mode.config(text=int_txt, fg=int_fg, bg=int_bg)
        self.int_visor_box.config(highlightbackground=int_fg)

        self._update_meter(self.bar_weight, self.lbl_weight_val, snap.weight, snap.max_weight)
        self._update_meter(self.bar_pass, self.lbl_pass_val, snap.n_passengers, snap.max_passengers)
        self._update_meter(self.bar_dtime, self.lbl_dtime_val, snap.door_open_time, snap.max_door_open_time)

        can_open_btn = (
            snap.direction == DIR_STOPPED
            and snap.is_maintenance == 0
            and snap.door == DOOR_CLOSED
            and snap.state != STATE_OPENING
        )
        can_close_btn = (
            snap.direction == DIR_STOPPED
            and snap.is_maintenance == 0
            and snap.door == DOOR_OPEN
        )
        can_board = snap.direction == DIR_STOPPED and snap.door == DOOR_OPEN
        can_unboard = can_board and snap.n_passengers > 0
        can_block_toggle = snap.door == DOOR_OPEN

        self.btn_open_door.config(
            state="normal" if can_open_btn else "disabled",
            bg="#0284c7" if can_open_btn else "#374151",
        )
        self.btn_close_door.config(
            state="normal" if can_close_btn else "disabled",
            bg="#0f766e" if can_close_btn else "#374151",
        )
        self.btn_add_pass.config(
            state="normal" if can_board else "disabled",
            bg="#16a34a" if can_board else "#374151",
        )
        self.btn_rem_pass.config(
            state="normal" if can_unboard else "disabled",
            bg="#dc2626" if can_unboard else "#374151",
        )

        if snap.door_blocked:
            self.btn_block.config(
                text="Desbloquear porta",
                state="normal" if can_block_toggle else "disabled",
                bg="#dc2626" if can_block_toggle else "#374151",
            )
        else:
            self.btn_block.config(
                text="Bloquear porta",
                state="normal" if can_block_toggle else "disabled",
                bg="#475569" if can_block_toggle else "#374151",
            )

        if snap.maintenance_requested:
            self.btn_maint.config(text="Manutenção: ON", bg="#d97706")
        else:
            self.btn_maint.config(text="Manutenção: OFF", bg="#475569")

        st_color = STATE_COLORS.get(snap.state, "#475569")
        self.lbl_state_pill.config(text=STATE_LABELS.get(snap.state, str(snap.state)), bg=st_color)

        if snap.door == DOOR_OPEN:
            if snap.door_open_time >= snap.max_door_open_time:
                door_txt = "Quebrada"
            elif snap.state == STATE_CLOSING:
                door_txt = "Aberta (fechando)"
            else:
                door_txt = "Aberta"
        else:
            door_txt = "Fechada"

        if snap.has_obj_up and snap.has_obj_down:
            obj_txt = "Subir e descer"
        elif snap.has_obj_up:
            obj_txt = "Subir"
        elif snap.has_obj_down:
            obj_txt = "Descer"
        else:
            obj_txt = "Nenhuma"

        if snap.is_maintenance:
            maint_txt = "Ativa" if snap.maintenance_requested else "Ativa (saindo)"
        else:
            maint_txt = "Solicitada" if snap.maintenance_requested else "Inativa"

        self.info_vars["level"].config(text=f"{snap.level} / {snap.max_levels}")
        self.info_vars["direction"].config(text=DIR_LABELS.get(snap.direction, "?"))
        self.info_vars["broader_dir"].config(text=DIR_LABELS.get(snap.broader_direction, "?"))
        self.info_vars["door"].config(
            text=door_txt,
            fg="#ef4444" if snap.door_open_time >= snap.max_door_open_time else ("#38bdf8" if snap.door == DOOR_OPEN else FG_TEXT),
        )
        self.info_vars["door_blocked"].config(
            text="Sim" if snap.door_blocked else "Não",
            fg="#ef4444" if snap.door_blocked else "#22c55e",
        )
        self.info_vars["maint"].config(
            text=maint_txt,
            fg="#f59e0b" if (snap.is_maintenance or snap.maintenance_requested) else FG_TEXT,
        )
        self.info_vars["can_close"].config(
            text="Sim" if snap.can_close else "Não",
            fg="#22c55e" if snap.can_close else "#f59e0b",
        )
        self.info_vars["objectives"].config(text=obj_txt)
        self.info_vars["exception"].config(
            text="Sim" if snap.exception else "Não",
            fg="#ef4444" if snap.exception else "#22c55e",
        )

        self._draw_shaft(snap)

    def _draw_shaft(self, snap: ElevatorSnapshot):
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 200)
        h = max(c.winfo_height(), 420)

        pad_x = 16
        pad_y = 14
        shaft_left = pad_x + 28
        shaft_right = w - pad_x
        floor_h = (h - 2 * pad_y) / 5.0

        c.create_rectangle(shaft_left, pad_y, shaft_right, h - pad_y, fill="#020617", outline="#374151", width=2)
        c.create_line(shaft_left + 10, pad_y, shaft_left + 10, h - pad_y, fill="#1f2937", width=3)
        c.create_line(shaft_right - 10, pad_y, shaft_right - 10, h - pad_y, fill="#1f2937", width=3)

        for floor in range(1, 6):
            idx_from_top = 5 - floor
            y_top = pad_y + idx_from_top * floor_h
            y_bot = y_top + floor_h
            c.create_line(shaft_left, y_bot, shaft_right, y_bot, fill="#1f2937", dash=(4, 4))

            is_here = snap.level == floor
            c.create_text(
                pad_x + 12,
                (y_top + y_bot) / 2,
                text=str(floor),
                fill="#38bdf8" if is_here else "#6b7280",
                font=("Consolas", 11, "bold"),
            )

            has_req = (
                snap.req_int[floor - 1]
                or (floor <= 4 and snap.req_up[floor - 1])
                or (floor >= 2 and snap.req_down[floor - 1])
            )
            if has_req:
                c.create_oval(
                    shaft_right - 12,
                    (y_top + y_bot) / 2 - 5,
                    shaft_right - 2,
                    (y_top + y_bot) / 2 + 5,
                    fill="#f59e0b",
                    outline="",
                )

        cab_left = shaft_left + 16
        cab_right = shaft_right - 16
        cab_w = cab_right - cab_left
        cab_h = floor_h - 14
        cab_top = pad_y + (5.0 - self.anim_level) * floor_h + 7
        cab_bot = cab_top + cab_h
        cx = (cab_left + cab_right) / 2

        c.create_line(cx - 4, pad_y, cx - 4, cab_top, fill="#4b5563", width=2)
        c.create_line(cx + 4, pad_y, cx + 4, cab_top, fill="#4b5563", width=2)

        border_col = STATE_COLORS.get(snap.state, "#38bdf8")
        if snap.door_open_time >= snap.max_door_open_time:
            border_col = "#ef4444"

        interior_col = "#1f2937" if not snap.is_maintenance else "#422006"
        c.create_rectangle(cab_left, cab_top, cab_right, cab_bot, fill=interior_col, outline=border_col, width=3)

        if snap.n_passengers > 0:
            shown = min(snap.n_passengers, 8)
            spacing = (cab_w - 20) / max(shown, 1)
            over = snap.n_passengers > snap.max_passengers or snap.weight > snap.max_weight
            p_col = "#ef4444" if over else "#38bdf8"
            for p in range(shown):
                px = cab_left + 10 + spacing * (p + 0.5)
                py_head = cab_bot - 26
                c.create_oval(px - 4, py_head - 4, px + 4, py_head + 4, fill=p_col, outline="")
                c.create_rectangle(px - 4, py_head + 5, px + 4, cab_bot - 6, fill=p_col, outline="")

        half_w = cab_w / 2.0
        leaf_w = max(4.0, half_w * (1.0 - 0.85 * self.anim_door_open))
        door_fill = "#4b5563"
        if snap.state == STATE_CLOSING and snap.door == DOOR_OPEN:
            door_fill = "#0369a1"
        elif snap.state == STATE_OPENING:
            door_fill = "#6d28d9"

        c.create_rectangle(
            cab_left + 2, cab_top + 2, cab_left + leaf_w, cab_bot - 2,
            fill=door_fill, outline="#9ca3af", width=1,
        )
        c.create_rectangle(
            cab_right - leaf_w, cab_top + 2, cab_right - 2, cab_bot - 2,
            fill=door_fill, outline="#9ca3af", width=1,
        )

        if snap.door_blocked:
            y_beam = (cab_top + cab_bot) / 2
            c.create_line(cab_left + 4, y_beam, cab_right - 4, y_beam, fill="#ef4444", width=3, dash=(6, 3))

        dir_sym = "▲" if snap.direction == DIR_UP else ("▼" if snap.direction == DIR_DOWN else "■")
        c.create_rectangle(cab_left + 8, cab_top + 4, cab_right - 8, cab_top + 20, fill="#020617", outline="")
        c.create_text(
            cx,
            cab_top + 12,
            text=f"{dir_sym} {snap.level}  P:{snap.n_passengers} W:{snap.weight}",
            fill="#f8fafc",
            font=("Consolas", 8, "bold"),
        )

    def _animation_loop(self):
        snap = self.rt.snapshot()
        target_lvl = float(snap.level)
        target_door = 1.0 if snap.door == DOOR_OPEN else 0.0

        changed = False
        if abs(self.anim_level - target_lvl) > 0.01:
            self.anim_level += (target_lvl - self.anim_level) * 0.25
            changed = True
        else:
            self.anim_level = target_lvl

        if abs(self.anim_door_open - target_door) > 0.01:
            self.anim_door_open += (target_door - self.anim_door_open) * 0.28
            changed = True
        else:
            self.anim_door_open = target_door

        if changed:
            self._draw_shaft(snap)

        self.root.after(30, self._animation_loop)

    def _blink_loop(self):
        self.blink_on = not self.blink_on
        snap = self.rt.snapshot()
        for floor, btn in self.hall_up_btns.items():
            i = floor - 1
            if snap.led_up[i] == LED_BLINK:
                self._style_call_button(btn, "▲", snap.led_up[i], snap.pressed_up[i], snap.ptime_up[i])
        for floor, btn in self.hall_down_btns.items():
            i = floor - 1
            if snap.led_down[i] == LED_BLINK:
                self._style_call_button(btn, "▼", snap.led_down[i], snap.pressed_down[i], snap.ptime_down[i])
        for floor, btn in self.cabin_btns.items():
            i = floor - 1
            if snap.led_int[i] == LED_BLINK:
                self._style_call_button(btn, str(floor), snap.led_int[i], snap.pressed_int[i], snap.ptime_int[i])
        self.root.after(280, self._blink_loop)


def resolve_source_dir(root: tk.Tk) -> Path:
    if len(sys.argv) > 1:
        p = Path(sys.argv[1]).resolve()
        if has_all_c_files(p):
            return p

    for candidate in (Path(__file__).resolve().parent, Path.cwd()):
        if has_all_c_files(candidate):
            return candidate

    chosen = filedialog.askdirectory(title="Pasta dos arquivos C")
    if not chosen:
        sys.exit(0)
    return Path(chosen).resolve()


def main():
    root = tk.Tk()
    root.withdraw()

    src_dir = resolve_source_dir(root)
    try:
        runtime = ElevatorBRuntime(src_dir)
    except Exception as exc:
        messagebox.showerror("Erro", str(exc))
        sys.exit(1)

    root.deiconify()
    ElevatorGUI(root, runtime)
    root.mainloop()


if __name__ == "__main__":
    main()
