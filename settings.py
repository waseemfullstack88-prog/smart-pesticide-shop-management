import tkinter as tk
from tkinter import ttk, messagebox
import database

class SettingsFrame(tk.Frame):
    def __init__(self, parent, user):
        super().__init__(parent, bg="#f0f4f0")
        self.user = user
        self._build_ui()

    def _build_ui(self):
        title_bar = tk.Frame(self, bg="#37474f", pady=10)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="Settings",
                 font=("Georgia", 15, "bold"), bg="#37474f", fg="white").pack(side="left", padx=20)

        content = tk.Frame(self, bg="#f0f4f0", padx=30, pady=20)
        content.pack(fill="both", expand=True)

        # Change Password
        pw_frame = tk.LabelFrame(content, text=" Change Password ",
                                  font=("Segoe UI", 11, "bold"), bg="#f0f4f0", padx=15, pady=15)
        pw_frame.pack(fill="x", pady=(0, 20))

        self.old_pw = tk.StringVar()
        self.new_pw = tk.StringVar()
        self.conf_pw = tk.StringVar()

        for i, (label, var) in enumerate([
            ("Current Password:", self.old_pw),
            ("New Password:", self.new_pw),
            ("Confirm Password:", self.conf_pw)
        ]):
            tk.Label(pw_frame, text=label, font=("Segoe UI", 10, "bold"),
                     bg="#f0f4f0", anchor="w").grid(row=i, column=0, sticky="w", pady=5, padx=(0, 15))
            tk.Entry(pw_frame, textvariable=var, show="*", font=("Segoe UI", 10),
                     width=25, relief="solid", bd=1).grid(row=i, column=1, sticky="w", pady=5)

        tk.Button(pw_frame, text="Change Password", font=("Segoe UI", 10, "bold"),
                  bg="#37474f", fg="white", relief="flat", cursor="hand2",
                  command=self.change_password, padx=15, pady=6).grid(row=3, column=1, sticky="w", pady=10)

        # Shop Info
        shop_frame = tk.LabelFrame(content, text=" Shop Information ",
                                    font=("Segoe UI", 11, "bold"), bg="#f0f4f0", padx=15, pady=15)
        shop_frame.pack(fill="x", pady=(0, 20))
        tk.Label(shop_frame, text="Shop Name:", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").grid(row=0, column=0, sticky="w", pady=5, padx=(0, 15))
        self.shop_name_var = tk.StringVar(value=database.get_setting("shop_name", "Smart Pesticide Shop"))
        tk.Entry(shop_frame, textvariable=self.shop_name_var, font=("Segoe UI", 10),
                 width=35, relief="solid", bd=1).grid(row=0, column=1, sticky="w", pady=5)
        tk.Label(shop_frame, text="Address:", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").grid(row=1, column=0, sticky="w", pady=5)
        self.shop_addr_var = tk.StringVar(value=database.get_setting("shop_addr", "Lahore, Punjab, Pakistan"))
        tk.Entry(shop_frame, textvariable=self.shop_addr_var, font=("Segoe UI", 10),
                 width=35, relief="solid", bd=1).grid(row=1, column=1, sticky="w", pady=5)
        tk.Label(shop_frame, text="Phone:", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").grid(row=2, column=0, sticky="w", pady=5)
        self.shop_phone_var = tk.StringVar(value=database.get_setting("shop_phone", "0300-0000000"))
        tk.Entry(shop_frame, textvariable=self.shop_phone_var, font=("Segoe UI", 10),
                 width=35, relief="solid", bd=1).grid(row=2, column=1, sticky="w", pady=5)
        tk.Button(shop_frame, text="Save Info", font=("Segoe UI", 10, "bold"),
                  bg="#4caf50", fg="white", relief="flat", cursor="hand2",
                  command=self.save_shop_info,
                  padx=15, pady=6).grid(row=3, column=1, sticky="w", pady=10)

        # About
        about = tk.LabelFrame(content, text=" About ",
                               font=("Segoe UI", 11, "bold"), bg="#f0f4f0", padx=15, pady=15)
        about.pack(fill="x")
        info = [
            ("Project:", "Smart Pesticide Shop Management System"),
            ("Version:", "1.0.0"),
            ("Technology:", "Python 3 + Tkinter + SQLite3"),
        ]
        for i, (label, value) in enumerate(info):
            tk.Label(about, text=label, font=("Segoe UI", 10, "bold"),
                     bg="#f0f4f0", fg="#555").grid(row=i, column=0, sticky="w", pady=2, padx=(0, 15))
            tk.Label(about, text=value, font=("Segoe UI", 10),
                     bg="#f0f4f0", fg="#111").grid(row=i, column=1, sticky="w", pady=2)

    def change_password(self):
        old = self.old_pw.get()
        new = self.new_pw.get()
        conf = self.conf_pw.get()
        if not old or not new or not conf:
            messagebox.showerror("Error", "Fill all fields.")
            return
        if new != conf:
            messagebox.showerror("Error", "New passwords do not match.")
            return
        if len(new) < 4:
            messagebox.showerror("Error", "Password must be at least 4 characters.")
            return
        conn = database.get_connection()
        try:
            user = conn.execute("SELECT * FROM users WHERE id=? AND password=?",
                                 (self.user["id"], old)).fetchone()
            if not user:
                messagebox.showerror("Error", "Current password is incorrect.")
                return
            conn.execute("UPDATE users SET password=? WHERE id=?", (new, self.user["id"]))
            conn.commit()
        finally:
            conn.close()
        messagebox.showinfo("Success", "Password changed successfully!")
        self.old_pw.set("")
        self.new_pw.set("")
        self.conf_pw.set("")

    def save_shop_info(self):
        database.set_setting("shop_name", self.shop_name_var.get().strip())
        database.set_setting("shop_addr", self.shop_addr_var.get().strip())
        database.set_setting("shop_phone", self.shop_phone_var.get().strip())
        messagebox.showinfo("Saved", "Shop info saved successfully. It will appear on new invoices.")
