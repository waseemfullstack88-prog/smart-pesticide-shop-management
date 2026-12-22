import tkinter as tk
from tkinter import ttk, messagebox
import database

class CustomersFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f0")
        self._build_ui()
        self.load_data()

    def _build_ui(self):
        title_bar = tk.Frame(self, bg="#6a1b9a", pady=10)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="Customer Management",
                 font=("Georgia", 15, "bold"), bg="#6a1b9a", fg="white").pack(side="left", padx=20)

        bar = tk.Frame(self, bg="#f3e5f5", pady=8, padx=15)
        bar.pack(fill="x")
        tk.Label(bar, text="Search:", font=("Segoe UI", 10, "bold"), bg="#f3e5f5").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self.load_data())
        tk.Entry(bar, textvariable=self.search_var, font=("Segoe UI", 11),
                 width=30, relief="solid", bd=1).pack(side="left", padx=6)

        for text, cmd, color in [("Add Customer", self.add, "#6a1b9a"),
                                  ("Edit", self.edit, "#388e3c"),
                                  ("Delete", self.delete, "#d32f2f"),
                                  ("View Purchases", self.view_purchases, "#e65100")]:
            tk.Button(bar, text=text, font=("Segoe UI", 9, "bold"), bg=color, fg="white",
                      relief="flat", cursor="hand2", command=cmd, padx=10, pady=4).pack(side="right", padx=3)

        tf = tk.Frame(self, bg="#f0f4f0")
        tf.pack(fill="both", expand=True, padx=15, pady=10)
        cols = ("ID", "Name", "Phone", "Address", "Total Purchases", "Added On")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
        for col, w in zip(cols, [50, 220, 130, 280, 130, 140]):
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
            query = """SELECT c.*, COALESCE(SUM(s.total_amount),0) as total_purchase
                       FROM customers c LEFT JOIN sales s ON c.id=s.customer_id WHERE 1=1"""
            params = []
            if search:
                query += " AND (c.name LIKE ? OR c.phone LIKE ?)"
                params += [f"%{search}%", f"%{search}%"]
            query += " GROUP BY c.id ORDER BY c.name"
            rows = conn.execute(query, params).fetchall()
        finally:
            conn.close()
        for row in rows:
            self.tree.insert("", "end", values=(
                row["id"], row["name"], row["phone"] or "",
                row["address"] or "",
                "Rs {:,.0f}".format(row["total_purchase"]),
                row["created_at"][:10]))

    def _get_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a customer first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def add(self):
        CustomerForm(self, None, self.load_data)

    def edit(self):
        cid = self._get_selected()
        if cid:
            CustomerForm(self, cid, self.load_data)

    def delete(self):
        cid = self._get_selected()
        if not cid:
            return
        if messagebox.askyesno("Confirm", "Delete this customer?"):
            conn = database.get_connection()
            try:
                conn.execute("DELETE FROM customers WHERE id=?", (cid,))
                conn.commit()
            finally:
                conn.close()
            self.load_data()

    def view_purchases(self):
        cid = self._get_selected()
        if not cid:
            return
        sel = self.tree.item(self.tree.selection()[0])["values"]
        CustomerPurchasesWindow(self, cid, sel[1])


class CustomerForm(tk.Toplevel):
    def __init__(self, parent, cid, on_save):
        super().__init__(parent)
        self.cid = cid
        self.on_save = on_save
        self.title("Edit Customer" if cid else "Add Customer")
        self.geometry("420x300")
        self.resizable(False, False)
        self.configure(bg="#f0f4f0")
        self.grab_set()
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry("420x300+{}+{}".format((sw-420)//2, (sh-300)//2))
        self._build()
        if cid:
            self._load()

    def _build(self):
        tk.Label(self, text="Customer Details", font=("Georgia", 13, "bold"),
                 bg="#6a1b9a", fg="white", pady=10).pack(fill="x")
        f = tk.Frame(self, bg="#f0f4f0", padx=25, pady=15)
        f.pack(fill="both", expand=True)
        self.vars = {k: tk.StringVar() for k in ["name", "phone", "address"]}
        for i, (label, key) in enumerate([("Name *", "name"), ("Phone", "phone"), ("Address", "address")]):
            tk.Label(f, text=label, font=("Segoe UI", 10, "bold"),
                     bg="#f0f4f0", fg="#333", anchor="w").grid(row=i, column=0, sticky="w", pady=5, padx=(0,12))
            tk.Entry(f, textvariable=self.vars[key], font=("Segoe UI", 10),
                     width=28, relief="solid", bd=1).grid(row=i, column=1, sticky="ew", pady=5)
        f.columnconfigure(1, weight=1)
        bf = tk.Frame(self, bg="#f0f4f0", pady=10)
        bf.pack()
        tk.Button(bf, text="Save", font=("Segoe UI", 11, "bold"), bg="#6a1b9a", fg="white",
                  relief="flat", cursor="hand2", command=self.save, padx=25, pady=7).pack(side="left", padx=10)
        tk.Button(bf, text="Cancel", font=("Segoe UI", 11), bg="#9e9e9e", fg="white",
                  relief="flat", cursor="hand2", command=self.destroy, padx=25, pady=7).pack(side="left")

    def _load(self):
        conn = database.get_connection()
        try:
            c = conn.execute("SELECT * FROM customers WHERE id=?", (self.cid,)).fetchone()
        finally:
            conn.close()
        if c:
            self.vars["name"].set(c["name"])
            self.vars["phone"].set(c["phone"] or "")
            self.vars["address"].set(c["address"] or "")

    def save(self):
        name = self.vars["name"].get().strip()
        if not name:
            messagebox.showerror("Error", "Customer name is required.")
            return
        conn = database.get_connection()
        try:
            if self.cid:
                conn.execute("UPDATE customers SET name=?,phone=?,address=? WHERE id=?",
                             (name, self.vars["phone"].get(), self.vars["address"].get(), self.cid))
            else:
                conn.execute("INSERT INTO customers (name,phone,address) VALUES (?,?,?)",
                             (name, self.vars["phone"].get(), self.vars["address"].get()))
            conn.commit()
        finally:
            conn.close()
        messagebox.showinfo("Saved", "Customer saved!")
        self.on_save()
        self.destroy()


class CustomerPurchasesWindow(tk.Toplevel):
    def __init__(self, parent, cid, name):
        super().__init__(parent)
        self.title("Purchase History: " + str(name))
        self.geometry("700x400")
        self.configure(bg="#f0f4f0")
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry("700x400+{}+{}".format((sw-700)//2, (sh-400)//2))
        tk.Label(self, text="Purchase History: " + str(name),
                 font=("Georgia", 13, "bold"), bg="#6a1b9a", fg="white", pady=8).pack(fill="x")
        tf = tk.Frame(self, bg="#f0f4f0")
        tf.pack(fill="both", expand=True, padx=10, pady=10)
        cols = ("Invoice No", "Total", "Discount", "Paid", "Date")
        tree = ttk.Treeview(tf, columns=cols, show="headings")
        for col, w in zip(cols, [150, 120, 100, 120, 160]):
            tree.heading(col, text=col)
            tree.column(col, width=w)
        vsb = ttk.Scrollbar(tf, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        conn = database.get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM sales WHERE customer_id=? ORDER BY id DESC", (cid,)).fetchall()
        finally:
            conn.close()
        for row in rows:
            tree.insert("", "end", values=(
                row["invoice_no"],
                "Rs {:,.0f}".format(row["total_amount"]),
                "Rs {:,.0f}".format(row["discount"]),
                "Rs {:,.0f}".format(row["paid_amount"]),
                row["sale_date"][:16]))
