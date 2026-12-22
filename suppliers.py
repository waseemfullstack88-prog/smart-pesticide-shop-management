import tkinter as tk
from tkinter import ttk, messagebox
import database

class SuppliersFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f0")
        self._build_ui()
        self.load_data()

    def _build_ui(self):
        tk.Frame(self, bg="#1565c0", pady=10).pack(fill="x")
        title_bar = self.winfo_children()[0]
        tk.Label(title_bar, text="Supplier Management",
                 font=("Georgia", 15, "bold"), bg="#1565c0", fg="white").pack(side="left", padx=20)

        bar = tk.Frame(self, bg="#e3f2fd", pady=8, padx=15)
        bar.pack(fill="x")
        tk.Label(bar, text="Search:", font=("Segoe UI", 10, "bold"), bg="#e3f2fd").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self.load_data())
        tk.Entry(bar, textvariable=self.search_var, font=("Segoe UI", 11),
                 width=30, relief="solid", bd=1).pack(side="left", padx=6)

        for text, cmd, color in [("Add Supplier", self.add, "#1565c0"),
                                  ("Edit", self.edit, "#388e3c"),
                                  ("Delete", self.delete, "#d32f2f")]:
            tk.Button(bar, text=text, font=("Segoe UI", 9, "bold"), bg=color, fg="white",
                      relief="flat", cursor="hand2", command=cmd, padx=10, pady=4).pack(side="right", padx=3)

        tf = tk.Frame(self, bg="#f0f4f0")
        tf.pack(fill="both", expand=True, padx=15, pady=10)
        cols = ("ID", "Name", "Phone", "Email", "Address", "Added On")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
        for col, w in zip(cols, [50, 220, 130, 200, 250, 160]):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.edit())

    def load_data(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        search = self.search_var.get().strip()
        conn = database.get_connection()
        try:
            query = "SELECT * FROM suppliers WHERE 1=1"
            params = []
            if search:
                query += " AND (name LIKE ? OR phone LIKE ? OR email LIKE ?)"
                params += [f"%{search}%", f"%{search}%", f"%{search}%"]
            query += " ORDER BY name"
            rows = conn.execute(query, params).fetchall()
        finally:
            conn.close()
        for row in rows:
            self.tree.insert("", "end", values=(
                row["id"], row["name"], row["phone"] or "", row["email"] or "",
                row["address"] or "", row["created_at"][:10]))

    def _get_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a supplier first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def add(self):
        SupplierForm(self, None, self.load_data)

    def edit(self):
        sid = self._get_selected()
        if sid:
            SupplierForm(self, sid, self.load_data)

    def delete(self):
        sid = self._get_selected()
        if not sid:
            return
        if messagebox.askyesno("Confirm", "Delete this supplier?"):
            conn = database.get_connection()
            try:
                conn.execute("DELETE FROM suppliers WHERE id=?", (sid,))
                conn.commit()
            finally:
                conn.close()
            self.load_data()


class SupplierForm(tk.Toplevel):
    def __init__(self, parent, sid, on_save):
        super().__init__(parent)
        self.sid = sid
        self.on_save = on_save
        self.title("Edit Supplier" if sid else "Add Supplier")
        self.geometry("440x360")
        self.resizable(False, False)
        self.configure(bg="#f0f4f0")
        self.grab_set()
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry("440x360+{}+{}".format((sw-440)//2, (sh-360)//2))
        self._build()
        if sid:
            self._load()

    def _build(self):
        tk.Label(self, text="Supplier Details", font=("Georgia", 13, "bold"),
                 bg="#1565c0", fg="white", pady=10).pack(fill="x")
        f = tk.Frame(self, bg="#f0f4f0", padx=25, pady=15)
        f.pack(fill="both", expand=True)

        self.vars = {k: tk.StringVar() for k in ["name", "phone", "email", "address"]}
        for i, (label, key) in enumerate([("Name *", "name"), ("Phone", "phone"),
                                           ("Email", "email"), ("Address", "address")]):
            tk.Label(f, text=label, font=("Segoe UI", 10, "bold"),
                     bg="#f0f4f0", fg="#333", anchor="w").grid(row=i, column=0, sticky="w", pady=5, padx=(0,12))
            tk.Entry(f, textvariable=self.vars[key], font=("Segoe UI", 10),
                     width=28, relief="solid", bd=1).grid(row=i, column=1, sticky="ew", pady=5)
        f.columnconfigure(1, weight=1)

        bf = tk.Frame(self, bg="#f0f4f0", pady=10)
        bf.pack()
        tk.Button(bf, text="Save", font=("Segoe UI", 11, "bold"), bg="#1565c0", fg="white",
                  relief="flat", cursor="hand2", command=self.save, padx=25, pady=7).pack(side="left", padx=10)
        tk.Button(bf, text="Cancel", font=("Segoe UI", 11), bg="#9e9e9e", fg="white",
                  relief="flat", cursor="hand2", command=self.destroy, padx=25, pady=7).pack(side="left")

    def _load(self):
        conn = database.get_connection()
        try:
            s = conn.execute("SELECT * FROM suppliers WHERE id=?", (self.sid,)).fetchone()
        finally:
            conn.close()
        if s:
            self.vars["name"].set(s["name"])
            self.vars["phone"].set(s["phone"] or "")
            self.vars["email"].set(s["email"] or "")
            self.vars["address"].set(s["address"] or "")

    def save(self):
        name = self.vars["name"].get().strip()
        if not name:
            messagebox.showerror("Error", "Supplier name is required.")
            return
        conn = database.get_connection()
        try:
            if self.sid:
                conn.execute("UPDATE suppliers SET name=?,phone=?,email=?,address=? WHERE id=?",
                             (name, self.vars["phone"].get(), self.vars["email"].get(),
                              self.vars["address"].get(), self.sid))
            else:
                conn.execute("INSERT INTO suppliers (name,phone,email,address) VALUES (?,?,?,?)",
                             (name, self.vars["phone"].get(), self.vars["email"].get(), self.vars["address"].get()))
            conn.commit()
        finally:
            conn.close()
        messagebox.showinfo("Saved", "Supplier saved successfully!")
        self.on_save()
        self.destroy()
