import tkinter as tk
from tkinter import messagebox, ttk
import sqlite3
import hashlib

# ===== قاعدة البيانات =====
conn = sqlite3.connect("todo.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    task TEXT,
    completed INTEGER DEFAULT 0
)
""")
conn.commit()


class TodoApp:
    POMODORO_TIME = 25 * 60

    def __init__(self, root):
        self.root = root
        self.root.title("تطبيق المهام + Pomodoro")
        self.root.geometry("700x600")
        self.root.resizable(False, False)

        self.user_id = None
        self.tasks_widgets = {}
        self.create_login_screen()

    # ================== تسجيل الدخول ==================
    def create_login_screen(self):
        self.clear_root()
        tk.Label(self.root, text="تسجيل الدخول", font=("Cairo", 24, "bold")).pack(pady=20)

        tk.Label(self.root, text="اسم المستخدم", font=("Cairo", 14)).pack()
        self.username_entry = tk.Entry(self.root, font=("Cairo", 14))
        self.username_entry.pack(pady=5)

        tk.Label(self.root, text="كلمة المرور", font=("Cairo", 14)).pack()
        self.password_entry = tk.Entry(self.root, show="*", font=("Cairo", 14))
        self.password_entry.pack(pady=5)

        tk.Button(self.root, text="تسجيل الدخول", command=self.login,
                  bg="#0984e3", fg="white", font=("Cairo", 14)).pack(pady=10)

        tk.Button(self.root, text="تسجيل مستخدم جديد",
                  command=self.create_register_screen).pack()

    # ================== تسجيل مستخدم ==================
    def create_register_screen(self):
        self.clear_root()
        tk.Label(self.root, text="تسجيل حساب جديد", font=("Cairo", 24, "bold")).pack(pady=20)

        self.reg_username = tk.Entry(self.root, font=("Cairo", 14))
        self.reg_password = tk.Entry(self.root, show="*", font=("Cairo", 14))

        tk.Label(self.root, text="اسم المستخدم").pack()
        self.reg_username.pack(pady=5)

        tk.Label(self.root, text="كلمة المرور").pack()
        self.reg_password.pack(pady=5)

        tk.Button(self.root, text="تسجيل", command=self.register,
                  bg="#00b894", fg="white").pack(pady=10)

        tk.Button(self.root, text="عودة", command=self.create_login_screen).pack()

    def register(self):
        u = self.reg_username.get()
        p = self.reg_password.get()
        if not u or not p:
            messagebox.showerror("خطأ", "املأ جميع الحقول")
            return

        hashed = hashlib.sha256(p.encode()).hexdigest()
        try:
            cursor.execute("INSERT INTO users VALUES (NULL, ?, ?)", (u, hashed))
            conn.commit()
            messagebox.showinfo("نجاح", "تم إنشاء الحساب")
            self.create_login_screen()
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "اسم المستخدم موجود")

    def login(self):
        u = self.username_entry.get()
        p = hashlib.sha256(self.password_entry.get().encode()).hexdigest()

        cursor.execute("SELECT id FROM users WHERE username=? AND password=?", (u, p))
        res = cursor.fetchone()
        if res:
            self.user_id = res[0]
            self.create_main_screen()
        else:
            messagebox.showerror("خطأ", "بيانات غير صحيحة")

    # ================== الشاشة الرئيسية ==================
    def create_main_screen(self):
        self.clear_root()

        top = tk.Frame(self.root)
        top.pack(pady=10, fill="x")

        tk.Label(top, text="قائمة المهام", font=("Cairo", 24, "bold")).pack(side="left", padx=10)
        tk.Button(top, text="المهام المنجزة", command=self.show_completed_tasks).pack(side="right")
        tk.Button(top, text="خروج", command=self.logout, bg="#d63031", fg="white").pack(side="right", padx=5)

        entry = tk.Frame(self.root)
        entry.pack(pady=10)

        self.task_entry = tk.Entry(entry, width=40, font=("Cairo",
14))
        self.task_entry.pack(side="left", padx=5)

        tk.Button(entry, text="إضافة", command=self.add_task,
                  bg="#00b894", fg="white").pack(side="left")

        self.task_frame = tk.Frame(self.root)
        self.task_frame.pack(fill="both", expand=True)

        self.load_tasks()

    # ================== المهام ==================
    def load_tasks(self):
        for w in self.task_frame.winfo_children():
            w.destroy()

        cursor.execute("SELECT id, task FROM tasks WHERE user_id=? AND completed=0", (self.user_id,))
        for task_id, text in cursor.fetchall():
            self.create_task_widget(task_id, text)

    def create_task_widget(self, task_id, text):
        frame = tk.Frame(self.task_frame, bd=1, relief="solid", bg="white")
        frame.pack(fill="x", padx=10, pady=5)

        tk.Label(frame, text=text, font=("Cairo", 14), bg="white").pack(side="left", padx=10)

        timer_label = tk.Label(frame, text="25:00", font=("Cairo", 12), bg="white")
        timer_label.pack(side="right", padx=5)

        btn = tk.Button(frame, text="▶️", command=lambda: self.toggle_pomodoro(task_id))
        btn.pack(side="right", padx=5)

        tk.Button(frame, text="تمت", command=lambda: self.complete_task(task_id)).pack(side="right")
        tk.Button(frame, text="حذف", command=lambda: self.delete_task(task_id),
                  bg="#ee5253", fg="white").pack(side="right")

        self.tasks_widgets[task_id] = {
            "time": self.POMODORO_TIME,
            "running": False,
            "label": timer_label,
            "button": btn
        }

    def add_task(self):
        text = self.task_entry.get()
        if text.strip():
            cursor.execute("INSERT INTO tasks VALUES (NULL, ?, ?, 0)", (self.user_id, text))
            conn.commit()
            self.task_entry.delete(0, "end")
            self.load_tasks()

    def delete_task(self, task_id):
        self.tasks_widgets.pop(task_id, None)
        cursor.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        conn.commit()
        self.load_tasks()

    def complete_task(self, task_id):
        self.tasks_widgets.pop(task_id, None)
        cursor.execute("UPDATE tasks SET completed=1 WHERE id=?", (task_id,))
        conn.commit()
        self.load_tasks()

    # ================== Pomodoro ==================
    def toggle_pomodoro(self, task_id):
        w = self.tasks_widgets[task_id]
        w["running"] = not w["running"]
        w["button"].config(text="⏸️" if w["running"] else "▶️")
        if w["running"]:
            self.run_timer(task_id)

    def run_timer(self, task_id):
        w = self.tasks_widgets.get(task_id)
        if not w or not w["running"]:
            return

        if w["time"] <= 0:
            messagebox.showinfo("Pomodoro", "انتهى الوقت ⏰")
            w["time"] = self.POMODORO_TIME
            w["running"] = False
            w["button"].config(text="▶️")
            return

        w["time"] -= 1
        m, s = divmod(w["time"], 60)
        w["label"].config(text=f"{m:02d}:{s:02d}")

        self.root.after(1000, lambda: self.run_timer(task_id))

    # ================== أخرى ==================
    def show_completed_tasks(self):
        win = tk.Toplevel(self.root)
        win.title("المهام المنجزة")

        cursor.execute("SELECT id, task FROM tasks WHERE user_id=? AND completed=1", (self.user_id,))
        for _, t in cursor.fetchall():
            tk.Label(win, text=t, font=("Cairo", 14)).pack(pady=3)

    def logout(self):
        self.user_id = None
        self.create_login_screen()

    def clear_root(self):
        for w in self.root.winfo_children():
            w.destroy()


# ===== تشغيل التطبيق =====
root = tk.Tk()
TodoApp(root)
root.mainloop()