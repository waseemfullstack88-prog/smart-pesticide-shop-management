import tkinter as tk
from tkinter import messagebox
import database

class LoginWindow:
    def __init__(self, root, on_success):
        self.root = root
        self.on_success = on_success
        self.root.title("Smart Pesticide Shop — Login")
        self.root.geometry("420x500")
        self.root.resizable(False, False)
        self.root.configure(bg="#1a2f1a")
        self._center_window(420, 500)
        self._build_ui()

    def _center_window(self, w, h):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg="#2d5a1b", pady=30)
        header.pack(fill="x")
        tk.Label(header, text="🌿", font=("Segoe UI Emoji", 36), bg="#2d5a1b", fg="white").pack()
        tk.Label(header, text="Smart Pesticide Shop", font=("Georgia", 18, "bold"),
                 bg="#2d5a1b", fg="#a8e063").pack()
        tk.Label(header, text="Management System", font=("Georgia", 11),
                 bg="#2d5a1b", fg="#c8e6a0").pack()

        # Form frame
        form = tk.Frame(self.root, bg="#1a2f1a", padx=40, pady=30)
        form.pack(fill="both", expand=True)

        tk.Label(form, text="Username", font=("Segoe UI", 11, "bold"),
                 bg="#1a2f1a", fg="#a8e063").pack(anchor="w", pady=(10, 3))
        self.username_var = tk.StringVar(value="admin")
        username_entry = tk.Entry(form, textvariable=self.username_var, font=("Segoe UI", 12),
                                  bg="#2a4a1a", fg="white", insertbackground="white",
                                  relief="flat", bd=8)
        username_entry.pack(fill="x", ipady=6)

        tk.Label(form, text="Password", font=("Segoe UI", 11, "bold"),
                 bg="#1a2f1a", fg="#a8e063").pack(anchor="w", pady=(18, 3))
        self.password_var = tk.StringVar(value="admin123")
        password_entry = tk.Entry(form, textvariable=self.password_var, show="●",
                                  font=("Segoe UI", 12), bg="#2a4a1a", fg="white",
                                  insertbackground="white", relief="flat", bd=8)
        password_entry.pack(fill="x", ipady=6)

        login_btn = tk.Button(form, text="LOGIN", font=("Segoe UI", 13, "bold"),
                              bg="#4caf50", fg="white", activebackground="#388e3c",
                              activeforeground="white", relief="flat", cursor="hand2",
                              command=self.login, bd=0, pady=10)
        login_btn.pack(fill="x", pady=(28, 0))

        tk.Label(form, text="Default: admin / admin123", font=("Segoe UI", 9),
                 bg="#1a2f1a", fg="#7a9a5a").pack(pady=(12, 0))

        password_entry.bind("<Return>", lambda e: self.login())
        username_entry.bind("<Return>", lambda e: password_entry.focus())

    def login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        if not username or not password:
            messagebox.showerror("Error", "Please enter username and password.")
            return
        conn = database.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
            user = cur.fetchone()
        finally:
            conn.close()
        if user:
            self.on_success(dict(user))
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
