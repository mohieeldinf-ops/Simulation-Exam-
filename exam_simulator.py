import os
import tkinter as tk
from tkinter import filedialog, messagebox
import pdfplumber
import re
import random

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

APP_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(APP_DIR, "oraspark_logo.png")

BRAND_NAME = "OraSpark"
BRAND_TAGLINE = "Exam Preparation Platform"
BRAND_URL = "oraspark.com"


def parse_pdf(path):
    parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
    return parse_text("\n".join(parts))


def parse_text(text):
    lines = [ln.rstrip() for ln in text.splitlines()]

    q_re = re.compile(r"^\s*(?:Q|Question\s*)?(\d+)[\.\)\:]\s+(.+)$", re.IGNORECASE)
    opt_re = re.compile(r"^\s*\(?([A-Ha-h])[\.\)]\s+(.+)$")
    ans_re = re.compile(
        r"^\s*[^\w(]{0,4}\s*(?:Answer|Ans|Correct(?:\s*Answer)?)\s*[\:\-]?\s*\(?([A-Ha-h])\)?\b",
        re.IGNORECASE,
    )
    meta_re = re.compile(r"^\s*(Domain|Category|Topic|Section|Subject)\s*[:\-]\s*(.+)$", re.IGNORECASE)

    questions = []
    current = None
    in_options = False

    def push():
        nonlocal current
        if current and current["options"] and current["answer"]:
            questions.append(current)
        current = None

    for ln in lines:
        if not ln.strip():
            continue

        m_ans = ans_re.match(ln)
        if m_ans and current is not None:
            current["answer"] = m_ans.group(1).upper()
            push()
            in_options = False
            continue

        m_meta = meta_re.match(ln)
        if m_meta and current is not None and not in_options:
            current["domain"] = m_meta.group(2).strip()
            continue

        m_opt = opt_re.match(ln)
        if m_opt and current is not None:
            in_options = True
            current["options"].append((m_opt.group(1).upper(), m_opt.group(2).strip()))
            continue

        m_q = q_re.match(ln)
        if m_q:
            push()
            current = {"text": m_q.group(2).strip(), "options": [], "answer": None, "domain": None}
            in_options = False
            continue

        if current is not None:
            if in_options and current["options"]:
                last = current["options"][-1]
                current["options"][-1] = (last[0], last[1] + " " + ln.strip())
            else:
                current["text"] += " " + ln.strip()

    push()
    return questions


class ExamApp:
    BG = "#0f1e3d"           # OraSpark navy
    CARD = "#1a2a4f"
    CARD_LIGHT = "#243559"
    ACCENT = "#ff6a1f"       # OraSpark orange
    ACCENT_HOVER = "#e85a10"
    OK = "#16a34a"
    BAD = "#dc2626"
    MUTED = "#94a3b8"
    TEXT = "#f1f5f9"

    def __init__(self, root):
        self.root = root
        self.root.title(f"{BRAND_NAME} Exam Simulator")
        self.root.geometry("960x720")
        self.root.configure(bg=self.BG)
        self._logo_img = self._load_logo(48)
        self._logo_img_sm = self._load_logo(32)

        self.exam_name = "CSM Practice Exam"
        self.questions = []
        self.shuffled = []
        self.user_answers = {}
        self.current_idx = 0
        self.time_left = 0
        self.timer_id = None
        self.pass_mark = 70
        self.duration_min = 30

        self.container = tk.Frame(root, bg=self.BG)
        self.container.pack(fill="both", expand=True)

        self.show_start_screen()

    def _load_logo(self, size):
        if not HAS_PIL or not os.path.isfile(LOGO_PATH):
            return None
        try:
            img = Image.open(LOGO_PATH)
            img.thumbnail((size, size), Image.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception:
            return None

    def _brand_header(self, parent, small=False):
        size = 32 if small else 48
        bar = tk.Frame(parent, bg=self.BG)
        bar.pack(fill="x", pady=(0, 10))
        logo = self._logo_img_sm if small else self._logo_img
        if logo is not None:
            tk.Label(bar, image=logo, bg=self.BG).pack(side="left", padx=(0, 12))
        title_font = ("Segoe UI", 16 if small else 22, "bold")
        sub_font = ("Segoe UI", 9 if small else 11)
        col = tk.Frame(bar, bg=self.BG)
        col.pack(side="left")
        tk.Label(col, text=BRAND_NAME, font=title_font, bg=self.BG, fg=self.TEXT).pack(anchor="w")
        if not small:
            tk.Label(col, text=BRAND_TAGLINE, font=sub_font, bg=self.BG, fg=self.ACCENT).pack(anchor="w")
        return bar

    def _brand_footer(self, parent):
        sep = tk.Frame(parent, bg=self.CARD_LIGHT, height=1)
        sep.pack(fill="x", pady=(10, 6), side="bottom")
        foot = tk.Label(parent, text=f"{BRAND_NAME}  •  {BRAND_URL}",
                        font=("Segoe UI", 9), bg=self.BG, fg=self.MUTED)
        foot.pack(side="bottom", pady=(0, 8))

    def _clear(self):
        for w in self.container.winfo_children():
            w.destroy()
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def show_start_screen(self):
        self._clear()
        self._brand_footer(self.container)
        f = tk.Frame(self.container, bg=self.BG, padx=50, pady=25)
        f.pack(fill="both", expand=True)

        self._brand_header(f)
        tk.Label(f, text="Exam Simulator", font=("Segoe UI", 22, "bold"), bg=self.BG, fg=self.TEXT).pack(anchor="w", pady=(5, 2))
        tk.Label(f, text="Load a PDF with multiple-choice questions and start your simulated exam",
                 font=("Segoe UI", 11), bg=self.BG, fg=self.MUTED).pack(anchor="w", pady=(0, 18))

        exam_box = tk.Frame(f, bg=self.CARD, padx=20, pady=15)
        exam_box.pack(fill="x", pady=6)
        tk.Label(exam_box, text="Exam name", font=("Segoe UI", 11, "bold"), bg=self.CARD, fg=self.TEXT).pack(anchor="w")
        self.exam_name_var = tk.StringVar(value=self.exam_name)
        tk.Entry(exam_box, textvariable=self.exam_name_var, font=("Segoe UI", 10)).pack(fill="x", pady=(6, 0), ipady=4)

        pdf_box = tk.Frame(f, bg=self.CARD, padx=20, pady=15)
        pdf_box.pack(fill="x", pady=6)
        tk.Label(pdf_box, text="PDF file", font=("Segoe UI", 11, "bold"), bg=self.CARD, fg=self.TEXT).pack(anchor="w")
        row = tk.Frame(pdf_box, bg=self.CARD)
        row.pack(fill="x", pady=(6, 0))
        self.pdf_var = tk.StringVar()
        tk.Entry(row, textvariable=self.pdf_var, font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True, ipady=4)
        tk.Button(row, text="Browse...", command=self.browse_pdf,
                  bg=self.ACCENT, fg="white", font=("Segoe UI", 10, "bold"),
                  bd=0, padx=15, pady=4, activebackground=self.ACCENT_HOVER, cursor="hand2").pack(side="left", padx=(8, 0))
        self.status_lbl = tk.Label(pdf_box, text="", font=("Segoe UI", 10), bg=self.CARD, fg=self.MUTED)
        self.status_lbl.pack(anchor="w", pady=(6, 0))

        settings = tk.Frame(f, bg=self.CARD, padx=20, pady=15)
        settings.pack(fill="x", pady=6)
        tk.Label(settings, text="Exam settings", font=("Segoe UI", 11, "bold"), bg=self.CARD, fg=self.TEXT).pack(anchor="w", pady=(0, 8))

        grid = tk.Frame(settings, bg=self.CARD)
        grid.pack(fill="x")

        def label(parent, text, row, col):
            tk.Label(parent, text=text, font=("Segoe UI", 10), bg=self.CARD, fg=self.MUTED).grid(row=row, column=col, sticky="w", padx=5, pady=5)

        label(grid, "Time limit (minutes):", 0, 0)
        self.duration_var = tk.IntVar(value=30)
        tk.Spinbox(grid, from_=1, to=600, textvariable=self.duration_var, width=8, font=("Segoe UI", 10)).grid(row=0, column=1, sticky="w", padx=5)

        label(grid, "Pass mark (%):", 0, 2)
        self.pass_var = tk.IntVar(value=70)
        tk.Spinbox(grid, from_=1, to=100, textvariable=self.pass_var, width=8, font=("Segoe UI", 10)).grid(row=0, column=3, sticky="w", padx=5)

        label(grid, "Number of questions (0 = all):", 1, 0)
        self.count_var = tk.IntVar(value=0)
        tk.Spinbox(grid, from_=0, to=999, textvariable=self.count_var, width=8, font=("Segoe UI", 10)).grid(row=1, column=1, sticky="w", padx=5)

        self.shuffle_var = tk.BooleanVar(value=True)
        tk.Checkbutton(grid, text="Shuffle question order", variable=self.shuffle_var,
                       bg=self.CARD, fg=self.TEXT, selectcolor=self.BG, activebackground=self.CARD,
                       activeforeground=self.TEXT, font=("Segoe UI", 10)).grid(row=1, column=2, columnspan=2, sticky="w", padx=5, pady=5)

        tk.Button(f, text="Start Exam", command=self.start_exam,
                  font=("Segoe UI", 13, "bold"), bg=self.ACCENT, fg="white",
                  bd=0, padx=30, pady=10, activebackground=self.ACCENT_HOVER,
                  cursor="hand2").pack(pady=18)

    def browse_pdf(self):
        path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")])
        if not path:
            return
        self.pdf_var.set(path)
        try:
            qs = parse_pdf(path)
            if not qs:
                self.status_lbl.config(text="No questions detected. Check the PDF format (see README).", fg=self.BAD)
                self.questions = []
            else:
                self.questions = qs
                self.status_lbl.config(text=f"Loaded {len(qs)} questions", fg=self.OK)
        except Exception as e:
            self.status_lbl.config(text=f"Error reading PDF: {e}", fg=self.BAD)
            self.questions = []

    def start_exam(self):
        if not self.questions:
            messagebox.showerror("No questions", "Load a valid PDF first.")
            return

        self.exam_name = self.exam_name_var.get().strip() or "Practice Exam"
        self.duration_min = self.duration_var.get()
        self.pass_mark = self.pass_var.get()
        count = self.count_var.get()

        self.shuffled = list(self.questions)
        if self.shuffle_var.get():
            random.shuffle(self.shuffled)
        if count > 0:
            self.shuffled = self.shuffled[:count]

        self.user_answers = {}
        self.current_idx = 0
        self.time_left = self.duration_min * 60

        self.show_exam_screen()
        self._tick()

    def show_exam_screen(self):
        self._clear()
        self._brand_footer(self.container)

        top = tk.Frame(self.container, bg=self.CARD, padx=20, pady=10)
        top.pack(fill="x")
        left = tk.Frame(top, bg=self.CARD)
        left.pack(side="left")
        if self._logo_img_sm is not None:
            tk.Label(left, image=self._logo_img_sm, bg=self.CARD).pack(side="left", padx=(0, 10))
        col = tk.Frame(left, bg=self.CARD)
        col.pack(side="left")
        tk.Label(col, text=BRAND_NAME, font=("Segoe UI", 11, "bold"), bg=self.CARD, fg=self.TEXT).pack(anchor="w")
        tk.Label(col, text=self.exam_name, font=("Segoe UI", 9), bg=self.CARD, fg=self.ACCENT).pack(anchor="w")

        right = tk.Frame(top, bg=self.CARD)
        right.pack(side="right")
        self.timer_lbl = tk.Label(right, text="", font=("Segoe UI", 14, "bold"), bg=self.CARD, fg="#fbbf24")
        self.timer_lbl.pack(anchor="e")
        self.counter_lbl = tk.Label(right, text="", font=("Segoe UI", 10), bg=self.CARD, fg=self.MUTED)
        self.counter_lbl.pack(anchor="e")

        self.q_frame = tk.Frame(self.container, bg=self.BG, padx=40, pady=25)
        self.q_frame.pack(fill="both", expand=True)

        nav = tk.Frame(self.container, bg=self.BG, padx=20, pady=12)
        nav.pack(fill="x")

        tk.Button(nav, text="<< Previous", command=self.prev_q,
                  bg=self.CARD_LIGHT, fg=self.TEXT, font=("Segoe UI", 10), bd=0,
                  padx=18, pady=8, activebackground=self.CARD, cursor="hand2").pack(side="left")

        tk.Button(nav, text="Submit Exam", command=self.confirm_submit,
                  bg=self.BAD, fg="white", font=("Segoe UI", 10, "bold"), bd=0,
                  padx=18, pady=8, activebackground="#b91c1c", cursor="hand2").pack(side="right")

        tk.Button(nav, text="Next >>", command=self.next_q,
                  bg=self.ACCENT, fg="white", font=("Segoe UI", 10, "bold"), bd=0,
                  padx=18, pady=8, activebackground=self.ACCENT_HOVER, cursor="hand2").pack(side="right", padx=10)

        self.render_question()

    def render_question(self):
        for w in self.q_frame.winfo_children():
            w.destroy()
        q = self.shuffled[self.current_idx]
        self.counter_lbl.config(text=f"Question {self.current_idx + 1} of {len(self.shuffled)}")

        if q.get("domain"):
            tk.Label(self.q_frame, text=f"Domain: {q['domain']}",
                     font=("Segoe UI", 10, "italic"), bg=self.BG, fg=self.MUTED,
                     anchor="w").pack(fill="x", pady=(0, 8))
        tk.Label(self.q_frame, text=q["text"],
                 font=("Segoe UI", 13), bg=self.BG, fg=self.TEXT,
                 wraplength=860, justify="left", anchor="w").pack(fill="x", pady=(0, 20))

        self.choice_var = tk.StringVar(value=self.user_answers.get(self.current_idx, ""))
        for letter, text in q["options"]:
            tk.Radiobutton(self.q_frame, text=f"  {letter})  {text}", value=letter,
                           variable=self.choice_var, font=("Segoe UI", 11),
                           bg=self.BG, fg=self.TEXT, selectcolor=self.CARD,
                           activebackground=self.BG, activeforeground=self.ACCENT,
                           wraplength=820, justify="left", anchor="w",
                           command=self._save_choice, cursor="hand2").pack(fill="x", pady=4, anchor="w")

    def _save_choice(self):
        self.user_answers[self.current_idx] = self.choice_var.get()

    def next_q(self):
        self._save_choice()
        if self.current_idx < len(self.shuffled) - 1:
            self.current_idx += 1
            self.render_question()

    def prev_q(self):
        self._save_choice()
        if self.current_idx > 0:
            self.current_idx -= 1
            self.render_question()

    def _tick(self):
        m, s = divmod(self.time_left, 60)
        color = "#fbbf24" if self.time_left > 60 else self.BAD
        self.timer_lbl.config(text=f"Time left: {m:02d}:{s:02d}", fg=color)
        if self.time_left <= 0:
            messagebox.showinfo("Time's up", "Time is over. Submitting your exam.")
            self.submit()
            return
        self.time_left -= 1
        self.timer_id = self.root.after(1000, self._tick)

    def confirm_submit(self):
        unanswered = len(self.shuffled) - len([a for a in self.user_answers.values() if a])
        msg = "Are you sure you want to submit?"
        if unanswered:
            msg = f"{unanswered} unanswered question(s). Submit anyway?"
        if messagebox.askyesno("Submit exam", msg):
            self.submit()

    def submit(self):
        self._save_choice()
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

        correct = 0
        wrong = []
        for i, q in enumerate(self.shuffled):
            ua = self.user_answers.get(i, "")
            if ua == q["answer"]:
                correct += 1
            else:
                wrong.append((i, q, ua))
        total = len(self.shuffled)
        score = (correct / total * 100) if total else 0
        passed = score >= self.pass_mark
        self.show_result(correct, total, score, passed, wrong)

    def show_result(self, correct, total, score, passed, wrong):
        self._clear()
        self._brand_footer(self.container)
        f = tk.Frame(self.container, bg=self.BG, padx=40, pady=25)
        f.pack(fill="both", expand=True)

        self._brand_header(f, small=True)

        tk.Label(f, text=self.exam_name, font=("Segoe UI", 14, "bold"),
                 bg=self.BG, fg=self.ACCENT).pack(pady=(5, 2))
        tk.Label(f, text="Result", font=("Segoe UI", 11),
                 bg=self.BG, fg=self.MUTED).pack(pady=(0, 10))

        badge = "PASSED" if passed else "FAILED"
        color = self.OK if passed else self.BAD
        tk.Label(f, text=badge, font=("Segoe UI", 38, "bold"), bg=self.BG, fg=color).pack(pady=(5, 5))

        card = tk.Frame(f, bg=self.CARD, padx=40, pady=25)
        card.pack(pady=8)
        tk.Label(card, text=f"{score:.1f}%", font=("Segoe UI", 36, "bold"), bg=self.CARD, fg=self.TEXT).pack()
        tk.Label(card, text=f"{correct} correct out of {total}", font=("Segoe UI", 14),
                 bg=self.CARD, fg=self.MUTED).pack(pady=4)
        tk.Label(card, text=f"Pass mark: {self.pass_mark}%", font=("Segoe UI", 11),
                 bg=self.CARD, fg=self.MUTED).pack()

        btn_row = tk.Frame(f, bg=self.BG)
        btn_row.pack(pady=20)
        if wrong:
            tk.Button(btn_row, text=f"Review wrong answers ({len(wrong)})",
                      command=lambda: self.show_review(wrong),
                      bg=self.CARD_LIGHT, fg=self.TEXT, font=("Segoe UI", 11, "bold"), bd=0,
                      padx=20, pady=10, activebackground=self.CARD, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_row, text="New exam", command=self.show_start_screen,
                  bg=self.ACCENT, fg="white", font=("Segoe UI", 11, "bold"), bd=0,
                  padx=20, pady=10, activebackground=self.ACCENT_HOVER, cursor="hand2").pack(side="left", padx=6)

    def show_review(self, wrong):
        self._clear()
        self._brand_footer(self.container)
        top = tk.Frame(self.container, bg=self.CARD, padx=20, pady=10)
        top.pack(fill="x")
        left = tk.Frame(top, bg=self.CARD)
        left.pack(side="left")
        if self._logo_img_sm is not None:
            tk.Label(left, image=self._logo_img_sm, bg=self.CARD).pack(side="left", padx=(0, 10))
        col = tk.Frame(left, bg=self.CARD)
        col.pack(side="left")
        tk.Label(col, text=self.exam_name, font=("Segoe UI", 11, "bold"), bg=self.CARD, fg=self.TEXT).pack(anchor="w")
        tk.Label(col, text=f"Review - {len(wrong)} wrong answer(s)",
                 font=("Segoe UI", 9), bg=self.CARD, fg=self.ACCENT).pack(anchor="w")
        correct = len(self.shuffled) - len(wrong)
        total = len(self.shuffled)
        score = correct / total * 100 if total else 0
        passed = score >= self.pass_mark
        tk.Button(top, text="Back to result",
                  command=lambda: self.show_result(correct, total, score, passed, wrong),
                  bg=self.CARD_LIGHT, fg="white", font=("Segoe UI", 10), bd=0,
                  padx=15, pady=6, cursor="hand2").pack(side="right")

        wrapper = tk.Frame(self.container, bg=self.BG)
        wrapper.pack(fill="both", expand=True)
        canvas = tk.Canvas(wrapper, bg=self.BG, highlightthickness=0)
        scroll = tk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=self.BG, padx=30, pady=20)
        inner_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def on_inner_config(_):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def on_canvas_config(e):
            canvas.itemconfig(inner_id, width=e.width)

        inner.bind("<Configure>", on_inner_config)
        canvas.bind("<Configure>", on_canvas_config)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))

        for idx, q, ua in wrong:
            box = tk.Frame(inner, bg=self.CARD, padx=15, pady=12)
            box.pack(fill="x", pady=8)
            tk.Label(box, text=f"Question {idx + 1}", font=("Segoe UI", 10, "bold"),
                     bg=self.CARD, fg=self.MUTED).pack(anchor="w")
            tk.Label(box, text=q["text"], font=("Segoe UI", 12),
                     bg=self.CARD, fg=self.TEXT, wraplength=800,
                     justify="left", anchor="w").pack(fill="x", pady=(4, 10))

            for letter, text in q["options"]:
                if letter == q["answer"]:
                    color = self.OK
                    prefix = "[OK] "
                elif letter == ua:
                    color = self.BAD
                    prefix = "[X]  "
                else:
                    color = self.MUTED
                    prefix = "     "
                tk.Label(box, text=f"{prefix}{letter}) {text}", font=("Segoe UI", 10),
                         bg=self.CARD, fg=color, wraplength=780,
                         justify="left", anchor="w").pack(fill="x", pady=1)

            ua_txt = ua if ua else "(no answer)"
            tk.Label(box, text=f"Your answer: {ua_txt}    |    Correct: {q['answer']}",
                     font=("Segoe UI", 10, "italic"), bg=self.CARD, fg="#cbd5e1").pack(anchor="w", pady=(10, 0))


def main():
    root = tk.Tk()
    ExamApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
