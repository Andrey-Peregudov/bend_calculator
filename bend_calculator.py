import os
import sys
import tkinter as tk
from tkinter import ttk

# База материалов: (коэффициент радиуса k, множитель матрицы V)
MATERIALS = {
    "Сталь Ст3 / 08кп / Сталь 20": (1.0, 8),
    "Нержавейка AISI 304 / 12Х18Н10Т": (1.0, 8),
    "Конструкционная сталь 09Г2С": (1.5, 8),
    "Алюминий мягкий (АМг2, АМг3, АД0)": (1.0, 6),
    "Алюминий полутвердый (АМг5, АМг6)": (2.0, 8),
    "Дюралюминий (Д16АТ)": (3.5, 10),
    "Медь / Латунь мягкая": (0.8, 6),
}

STANDARD_MATRICES = [4, 6, 8, 10, 12, 16, 20, 25, 32, 40, 50, 63, 80, 100]

# Палитра интерфейса
BG_MAIN = "#101D26"
BG_CARD = "#172733"
BG_INPUT = "#203443"
BORDER_CARD = "#2B3F4E"
TEXT_WHITE = "#F0F4F8"
TEXT_MUTED = "#879AA8"
ACCENT_CYAN = "#45B8AC"   # Внутренний радиус Rвн
ACCENT_AMBER = "#E59A3C"  # Наружный радиус Rнар
METAL_FILL = "#4E6879"


class DarkBendApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Внутренний радиус гиба листа — CAD")
        self.root.geometry("730x460")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_MAIN)

        # Загрузка иконки окна (работает и в .py, и внутри .exe)
        base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_path, "bend_calculator.png")
        if os.path.exists(icon_path):
            self.root.iconphoto(False, tk.PhotoImage(file=icon_path))

        self._setup_styles()
        self._build_ui()
        self._draw_schematic()
        self.update_calc()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground=BG_INPUT,
            background="#2B3F4E",
            foreground=TEXT_WHITE,
            arrowcolor=TEXT_WHITE,
            bordercolor=BORDER_CARD,
            lightcolor=BORDER_CARD,
            darkcolor=BORDER_CARD,
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", BG_INPUT)],
            foreground=[("readonly", TEXT_WHITE)],
            selectbackground=[("readonly", BG_INPUT)],
            selectforeground=[("readonly", TEXT_WHITE)],
        )
        self.root.option_add("*TCombobox*Listbox.background", BG_INPUT)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT_WHITE)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_CYAN)
        self.root.option_add("*TCombobox*Listbox.selectForeground", BG_MAIN)

    def _build_ui(self):
        container = tk.Frame(self.root, bg=BG_MAIN, padx=24, pady=18)
        container.pack(fill=tk.BOTH, expand=True)

        # --- Шапка ---
        tk.Label(
            container,
            text="КОНСТРУКТОРСКИЙ РАСЧЁТ / ЛИСТОВОЙ МЕТАЛЛ",
            font=("Segoe UI", 8, "bold"),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
        ).pack(anchor=tk.W)

        tk.Label(
            container,
            text="Внутренний радиус гиба листа",
            font=("Segoe UI", 17, "bold"),
            fg=TEXT_WHITE,
            bg=BG_MAIN,
        ).pack(anchor=tk.W, pady=(2, 0))

        tk.Label(
            container,
            text="Параметры сечения готовой детали для моделирования в CAD",
            font=("Segoe UI", 10),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
        ).pack(anchor=tk.W, pady=(0, 14))

        # --- Основная область (2 карточки) ---
        cards_frame = tk.Frame(container, bg=BG_MAIN)
        cards_frame.pack(fill=tk.BOTH, expand=True)

        # Левая карточка: Эскиз сечения
        left_card = tk.Frame(
            cards_frame,
            bg=BG_CARD,
            highlightbackground=BORDER_CARD,
            highlightthickness=1,
        )
        left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

        self.canvas = tk.Canvas(
            left_card, width=320, height=275, bg=BG_CARD, highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Правая карточка: Ввод и результаты
        right_card = tk.Frame(
            cards_frame,
            bg=BG_CARD,
            highlightbackground=BORDER_CARD,
            highlightthickness=1,
            padx=18,
            pady=14,
        )
        right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Выбор материала
        tk.Label(
            right_card, text="Материал:", font=("Segoe UI", 9), fg=TEXT_MUTED, bg=BG_CARD
        ).pack(anchor=tk.W)

        self.mat_var = tk.StringVar(value="Сталь Ст3 / 08кп / Сталь 20")
        mat_cb = ttk.Combobox(
            right_card,
            textvariable=self.mat_var,
            values=list(MATERIALS.keys()),
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 9),
            width=36,
        )
        mat_cb.pack(anchor=tk.W, pady=(2, 10))
        mat_cb.bind("<<ComboboxSelected>>", self.update_calc)

        # Ввод толщины
        thick_row = tk.Frame(right_card, bg=BG_CARD)
        thick_row.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            thick_row,
            text="Толщина листа S (мм):",
            font=("Segoe UI", 10, "bold"),
            fg=TEXT_WHITE,
            bg=BG_CARD,
        ).pack(side=tk.LEFT)

        self.thick_var = tk.StringVar(value="1.5")
        self.thick_var.trace_add("write", self.update_calc)
        thick_entry = tk.Entry(
            thick_row,
            textvariable=self.thick_var,
            width=8,
            font=("Segoe UI", 10, "bold"),
            bg=BG_INPUT,
            fg=TEXT_WHITE,
            insertbackground=TEXT_WHITE,
            relief=tk.FLAT,
            highlightbackground=BORDER_CARD,
            highlightthickness=1,
            justify="center",
        )
        thick_entry.pack(side=tk.RIGHT, ipady=2)

        # Разделитель
        tk.Frame(right_card, height=1, bg=BORDER_CARD).pack(fill=tk.X, pady=(2, 10))

        # --- Подписанные параметры ---
        row_rin = tk.Frame(right_card, bg=BG_CARD)
        row_rin.pack(fill=tk.X, pady=2)
        tk.Label(
            row_rin, text="Внутренний радиус:", font=("Segoe UI", 9), fg=TEXT_MUTED, bg=BG_CARD
        ).pack(side=tk.LEFT)
        self.lbl_r_in = tk.Label(
            row_rin, text="Rвн = 1.5 мм", font=("Segoe UI", 11, "bold"), fg=ACCENT_CYAN, bg=BG_CARD
        )
        self.lbl_r_in.pack(side=tk.RIGHT)

        row_s = tk.Frame(right_card, bg=BG_CARD)
        row_s.pack(fill=tk.X, pady=2)
        tk.Label(
            row_s, text="Толщина листа:", font=("Segoe UI", 9), fg=TEXT_MUTED, bg=BG_CARD
        ).pack(side=tk.LEFT)
        self.lbl_s = tk.Label(
            row_s, text="S = 1.5 мм", font=("Segoe UI", 10, "bold"), fg=TEXT_WHITE, bg=BG_CARD
        )
        self.lbl_s.pack(side=tk.RIGHT)

        row_rout = tk.Frame(right_card, bg=BG_CARD)
        row_rout.pack(fill=tk.X, pady=2)
        tk.Label(
            row_rout, text="Наружный радиус:", font=("Segoe UI", 9), fg=TEXT_MUTED, bg=BG_CARD
        ).pack(side=tk.LEFT)
        self.lbl_r_out = tk.Label(
            row_rout, text="Rнар = 3.0 мм", font=("Segoe UI", 10, "bold"), fg=ACCENT_AMBER, bg=BG_CARD
        )
        self.lbl_r_out.pack(side=tk.RIGHT)

        self.lbl_extra = tk.Label(
            right_card,
            text="Мин. полка (90°): 8.4 мм  |  Матрица: V12",
            font=("Segoe UI", 9),
            fg=TEXT_MUTED,
            bg=BG_CARD,
        )
        self.lbl_extra.pack(anchor=tk.W, pady=(12, 0))

        # --- Подвал ---
        tk.Label(
            container,
            text="Радиус на чертеже относится к готовой детали, а не к оснастке.",
            font=("Segoe UI", 9),
            fg=TEXT_MUTED,
            bg=BG_MAIN,
        ).pack(anchor=tk.W, pady=(12, 0))

    def _draw_schematic(self):
        """Отрисовка векторного эскиза сечения гиба 90° с динамическими значениями."""
        c = self.canvas
        cx, cy = 125, 120
        r_in, r_out = 46, 78

        # Заливка тела детали
        c.create_arc(
            cx - r_out, cy - r_out, cx + r_out, cy + r_out,
            start=180, extent=90, style=tk.PIESLICE, fill=METAL_FILL, outline=""
        )
        c.create_arc(
            cx - r_in, cy - r_in, cx + r_in, cy + r_in,
            start=180, extent=90, style=tk.PIESLICE, fill=BG_CARD, outline=""
        )
        c.create_rectangle(cx - r_out, 28, cx - r_in, cy + 1, fill=METAL_FILL, outline="")
        c.create_rectangle(cx - 1, cy + r_in, 235, cy + r_out, fill=METAL_FILL, outline="")

        # Контуры прямых участков
        edge_col = "#7C93A3"
        c.create_line(cx - r_out, 28, cx - r_in, 28, fill=edge_col, width=1.5)
        c.create_line(cx - r_out, 28, cx - r_out, cy, fill=edge_col, width=1.5)
        c.create_line(cx - r_in, 28, cx - r_in, cy, fill=edge_col, width=1.5)
        c.create_line(cx, cy + r_in, 235, cy + r_in, fill=edge_col, width=1.5)
        c.create_line(cx, cy + r_out, 235, cy + r_out, fill=edge_col, width=1.5)
        c.create_line(235, cy + r_in, 235, cy + r_out, fill=edge_col, width=1.5)

        # Цветные дуги радиусов
        c.create_arc(
            cx - r_in, cy - r_in, cx + r_in, cy + r_in,
            start=180, extent=90, style=tk.ARC, outline=ACCENT_CYAN, width=2.5
        )
        c.create_arc(
            cx - r_out, cy - r_out, cx + r_out, cy + r_out,
            start=180, extent=90, style=tk.ARC, outline=ACCENT_AMBER, width=2.5
        )

        # Центр дуг (перекрестие)
        c.create_line(cx - 4, cy, cx + 4, cy, fill=TEXT_MUTED, width=1)
        c.create_line(cx, cy - 4, cx, cy + 4, fill=TEXT_MUTED, width=1)

        # Выноска Rвн с динамическим текстом
        c.create_line(
            cx, cy, cx - 37, cy + 27,
            fill=ACCENT_CYAN, width=1.3, arrow=tk.LAST, arrowshape=(6, 7, 3)
        )
        c.create_line(cx, cy, cx + 16, cy - 16, fill=ACCENT_CYAN, width=1.2)
        c.create_line(cx + 16, cy - 16, cx + 92, cy - 16, fill=ACCENT_CYAN, width=1.2)
        self.canvas_rin_text = c.create_text(
            cx + 20, cy - 24, text="Rвн = 1.5", fill=ACCENT_CYAN, font=("Segoe UI", 9, "bold"), anchor=tk.W
        )

        # Выноска Rнар с динамическим текстом
        c.create_line(
            cx, cy, cx - 39, cy + 67,
            fill=ACCENT_AMBER, width=1.3, arrow=tk.LAST, arrowshape=(6, 7, 3)
        )
        c.create_line(cx, cy, cx + 22, cy + 16, fill=ACCENT_AMBER, width=1.2)
        c.create_line(cx + 22, cy + 16, cx + 102, cy + 16, fill=ACCENT_AMBER, width=1.2)
        self.canvas_rout_text = c.create_text(
            cx + 26, cy + 8, text="Rнар = 3", fill=ACCENT_AMBER, font=("Segoe UI", 9, "bold"), anchor=tk.W
        )

        # Размер толщины S справа с динамическим значением
        y1, y2 = cy + r_in, cy + r_out
        c.create_line(239, y1, 256, y1, fill=TEXT_MUTED, width=1)
        c.create_line(239, y2, 256, y2, fill=TEXT_MUTED, width=1)
        c.create_line(250, y1 - 14, 250, y1, fill=TEXT_WHITE, width=1.2, arrow=tk.LAST, arrowshape=(5, 6, 2.5))
        c.create_line(250, y2 + 14, 250, y2, fill=TEXT_WHITE, width=1.2, arrow=tk.LAST, arrowshape=(5, 6, 2.5))
        self.canvas_s_text = c.create_text(
            258, (y1 + y2) / 2, text="S = 1.5", fill=TEXT_WHITE, font=("Segoe UI", 9, "bold"), anchor=tk.W
        )

    def update_calc(self, *args):
        try:
            s = float(self.thick_var.get().replace(",", "."))
            if s <= 0:
                raise ValueError
        except ValueError:
            self.lbl_r_in.config(text="Rвн = —")
            self.lbl_s.config(text="S = —")
            self.lbl_r_out.config(text="Rнар = —")
            self.lbl_extra.config(text="Введите корректную толщину листа")
            self.canvas.itemconfig(self.canvas_rin_text, text="Rвн = —")
            self.canvas.itemconfig(self.canvas_rout_text, text="Rнар = —")
            self.canvas.itemconfig(self.canvas_s_text, text="S = —")
            return

        k, v_mult = MATERIALS[self.mat_var.get()]

        r_in = round(s * k, 1)
        r_out = round(r_in + s, 1)

        actual_mult = 6 if s < 1.5 and v_mult >= 8 else v_mult
        v_std = min(STANDARD_MATRICES, key=lambda x: abs(x - s * actual_mult))
        b_min = round(0.7 * v_std, 1)

        # Обновляем правую карточку
        self.lbl_r_in.config(text=f"Rвн = {r_in:g} мм")
        self.lbl_s.config(text=f"S = {s:g} мм")
        self.lbl_r_out.config(text=f"Rнар = {r_in:g} + {s:g} = {r_out:g} мм")
        self.lbl_extra.config(text=f"Мин. полка (90°): {b_min:g} мм  |  Матрица: V{v_std}")

        # Обновляем значения прямо на схеме слева
        self.canvas.itemconfig(self.canvas_rin_text, text=f"Rвн = {r_in:g}")
        self.canvas.itemconfig(self.canvas_rout_text, text=f"Rнар = {r_out:g}")
        self.canvas.itemconfig(self.canvas_s_text, text=f"S = {s:g}")


if __name__ == "__main__":
    root = tk.Tk()
    app = DarkBendApp(root)
    root.mainloop()

