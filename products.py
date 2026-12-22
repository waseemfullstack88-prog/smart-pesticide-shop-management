import tkinter as tk
from tkinter import ttk, messagebox
import database
from datetime import datetime

class ProductsFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f0")
        self._build_ui()
        self.load_products()

    def _build_ui(self):
        title_bar = tk.Frame(self, bg="#2d5a1b", pady=10)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="Product & Inventory Management",
                 font=("Georgia", 15, "bold"), bg="#2d5a1b", fg="white").pack(side="left", padx=20)

        bar = tk.Frame(self, bg="#e8f5e9", pady=8, padx=15)
        bar.pack(fill="x")
        tk.Label(bar, text="Search:", font=("Segoe UI", 10, "bold"), bg="#e8f5e9", fg="#333").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self.load_products())
        tk.Entry(bar, textvariable=self.search_var, font=("Segoe UI", 11),
                 width=25, relief="solid", bd=1).pack(side="left", padx=6)

        tk.Label(bar, text="Category:", font=("Segoe UI", 10, "bold"), bg="#e8f5e9", fg="#333").pack(side="left", padx=(10, 0))
        self.cat_var = tk.StringVar(value="All")
        cat_combo = ttk.Combobox(bar, textvariable=self.cat_var, width=14,
                                  values=["All","Insecticide","Herbicide","Fungicide","Fertilizer","Other"],
                                  state="readonly")
        cat_combo.pack(side="left", padx=6)
        cat_combo.bind("<<ComboboxSelected>>", lambda e: self.load_products())

        buttons = [
            ("Add Product", self.open_add_form, "#4caf50"),
            ("Edit", self.open_edit_form, "#1976d2"),
            ("Delete", self.delete_product, "#d32f2f"),
            ("Add Stock", self.add_stock, "#e65100"),
        ]
        for text, cmd, color in buttons:
            tk.Button(bar, text=text, font=("Segoe UI", 9, "bold"), bg=color, fg="white",
                      activebackground=color, relief="flat", cursor="hand2",
                      command=cmd, padx=10, pady=4).pack(side="right", padx=3)

        tree_frame = tk.Frame(self, bg="#f0f4f0")
        tree_frame.pack(fill="both", expand=True, padx=15, pady=10)

        cols = ("ID","Name","Category","Supplier","Purchase Price","Sale Price","Qty","Unit","Min Stock","Expiry Date","Status")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=20)
        widths = [40, 200, 100, 140, 110, 100, 60, 70, 80, 110, 90]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, minwidth=40)

        style = ttk.Style()
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=24)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        self.tree.tag_configure("low_stock", background="#fff3cd")
        self.tree.tag_configure("expired", background="#f8d7da")
        self.tree.tag_configure("normal", background="white")

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)
        self.tree.bind("<Double-1>", lambda e: self.open_edit_form())

        self.status_var = tk.StringVar()
        tk.Label(self, textvariable=self.status_var, font=("Segoe UI", 9),
                 bg="#e8f5e9", fg="#333", anchor="w", padx=15, pady=4).pack(fill="x")

    def load_products(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        search = self.search_var.get().strip()
        cat = self.cat_var.get()
        conn = database.get_connection()
        try:
            query = """SELECT p.id, p.name, p.category, s.name as supplier_name,
                       p.purchase_price, p.sale_price, p.quantity, p.unit,
                       p.min_stock, p.expiry_date
                       FROM products p LEFT JOIN suppliers s ON p.supplier_id = s.id WHERE 1=1"""
            params = []
            if search:
                query += " AND (p.name LIKE ? OR p.category LIKE ?)"
                params += [f"%{search}%", f"%{search}%"]
            if cat != "All":
                query += " AND p.category = ?"
                params.append(cat)
            query += " ORDER BY p.name"
            rows = conn.execute(query, params).fetchall()
        finally:
            conn.close()
        today = datetime.now().strftime("%Y-%m-%d")
        for row in rows:
            exp = row["expiry_date"] or ""
            if exp and exp < today:
                status = "Expired"; tag = "expired"
            elif row["quantity"] <= row["min_stock"]:
                status = "Low Stock"; tag = "low_stock"
            else:
                status = "OK"; tag = "normal"
            self.tree.insert("", "end", tags=(tag,), values=(
                row["id"], row["name"], row["category"] or "",
                row["supplier_name"] or "-",
                "Rs {:,.0f}".format(row["purchase_price"]),
                "Rs {:,.0f}".format(row["sale_price"]),
                row["quantity"], row["unit"] or "",
                row["min_stock"], exp or "N/A", status))
        self.status_var.set("  Total: {} products  |  Search: '{}' | Category: {}".format(len(rows), search, cat))

    def _get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select Product", "Please select a product first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def open_add_form(self):
        ProductForm(self, None, self.load_products)

    def open_edit_form(self):
        pid = self._get_selected_id()
        if pid:
            ProductForm(self, pid, self.load_products)

    def delete_product(self):
        pid = self._get_selected_id()
        if not pid:
            return
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this product?"):
            conn = database.get_connection()
            try:
                conn.execute("DELETE FROM products WHERE id=?", (pid,))
                conn.commit()
            finally:
                conn.close()
            messagebox.showinfo("Deleted", "Product deleted successfully.")
            self.load_products()

    def add_stock(self):
        pid = self._get_selected_id()
        if pid:
            AddStockDialog(self, pid, self.load_products)


class ProductForm(tk.Toplevel):
    def __init__(self, parent, product_id, on_save):
        super().__init__(parent)
        self.product_id = product_id
        self.on_save = on_save
        self.title("Edit Product" if product_id else "Add New Product")
        self.geometry("520x580")
        self.resizable(False, False)
        self.configure(bg="#f0f4f0")
        self.grab_set()
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry("520x580+{}+{}".format((sw-520)//2, (sh-580)//2))
        self._build_ui()
        if product_id:
            self._load_data()

    def _build_ui(self):
        tk.Label(self, text="Product Details", font=("Georgia", 14, "bold"),
                 bg="#2d5a1b", fg="white", pady=10).pack(fill="x")
        form = tk.Frame(self, bg="#f0f4f0", padx=25, pady=15)
        form.pack(fill="both", expand=True)

        self.name_var = tk.StringVar()
        self.cat_var = tk.StringVar()
        self.supplier_var = tk.StringVar()
        self.purchase_var = tk.StringVar()
        self.sale_var = tk.StringVar()
        self.qty_var = tk.StringVar()
        self.min_var = tk.StringVar(value="5")
        self.unit_var = tk.StringVar(value="Bottle")
        self.expiry_var = tk.StringVar()
        self.desc_var = tk.StringVar()

        def lbl(text, r):
            tk.Label(form, text=text, font=("Segoe UI", 10, "bold"),
                     bg="#f0f4f0", fg="#333", anchor="w").grid(row=r, column=0, sticky="w", pady=4, padx=(0,12))

        def ent(var, r):
            e = tk.Entry(form, textvariable=var, font=("Segoe UI", 10), width=30, relief="solid", bd=1)
            e.grid(row=r, column=1, sticky="ew", pady=4)
            return e

        lbl("Product Name *", 0); ent(self.name_var, 0)
        lbl("Category", 1)
        ttk.Combobox(form, textvariable=self.cat_var, width=28, state="readonly",
                     values=["Insecticide","Herbicide","Fungicide","Fertilizer","Other"]
                     ).grid(row=1, column=1, sticky="ew", pady=4)

        lbl("Supplier", 2)
        self.supplier_map = {}
        conn = database.get_connection()
        try:
            suppliers = conn.execute("SELECT id, name FROM suppliers").fetchall()
        finally:
            conn.close()
        snames = ["-- None --"] + [s["name"] for s in suppliers]
        for s in suppliers:
            self.supplier_map[s["name"]] = s["id"]
        ttk.Combobox(form, textvariable=self.supplier_var, values=snames, width=28, state="readonly"
                     ).grid(row=2, column=1, sticky="ew", pady=4)
        self.supplier_var.set("-- None --")

        lbl("Purchase Price (Rs)", 3); ent(self.purchase_var, 3)
        lbl("Sale Price (Rs) *", 4); ent(self.sale_var, 4)
        lbl("Quantity", 5); ent(self.qty_var, 5)
        lbl("Min Stock Level", 6); ent(self.min_var, 6)
        lbl("Unit", 7)
        ttk.Combobox(form, textvariable=self.unit_var, width=28, state="readonly",
                     values=["Bottle","Litre","Kg","Gram","Packet","Box","Bag","Piece"]
                     ).grid(row=7, column=1, sticky="ew", pady=4)
        lbl("Expiry Date (YYYY-MM-DD)", 8); ent(self.expiry_var, 8)
        lbl("Description", 9); ent(self.desc_var, 9)
        form.columnconfigure(1, weight=1)

        bf = tk.Frame(self, bg="#f0f4f0", pady=10)
        bf.pack()
        tk.Button(bf, text="Save", font=("Segoe UI", 11, "bold"),
                  bg="#4caf50", fg="white", relief="flat", cursor="hand2",
                  command=self.save, padx=25, pady=7).pack(side="left", padx=10)
        tk.Button(bf, text="Cancel", font=("Segoe UI", 11),
                  bg="#9e9e9e", fg="white", relief="flat", cursor="hand2",
                  command=self.destroy, padx=25, pady=7).pack(side="left")

    def _load_data(self):
        conn = database.get_connection()
        try:
            p = conn.execute(
                "SELECT p.*, s.name as sname FROM products p LEFT JOIN suppliers s ON p.supplier_id=s.id WHERE p.id=?",
                (self.product_id,)).fetchone()
        finally:
            conn.close()
        if p:
            self.name_var.set(p["name"])
            self.cat_var.set(p["category"] or "")
            self.purchase_var.set(str(p["purchase_price"]))
            self.sale_var.set(str(p["sale_price"]))
            self.qty_var.set(str(p["quantity"]))
            self.min_var.set(str(p["min_stock"]))
            self.unit_var.set(p["unit"] or "Bottle")
            self.expiry_var.set(p["expiry_date"] or "")
            self.desc_var.set(p["description"] or "")
            if p["sname"]:
                self.supplier_var.set(p["sname"])

    def save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror("Error", "Product name is required.")
            return
        try:
            purchase = float(self.purchase_var.get() or 0)
            sale = float(self.sale_var.get() or 0)
            qty = int(self.qty_var.get() or 0)
            min_stock = int(self.min_var.get() or 5)
        except ValueError:
            messagebox.showerror("Error", "Invalid numeric value in prices or quantities.")
            return
        supplier_id = self.supplier_map.get(self.supplier_var.get())
        expiry = self.expiry_var.get().strip()
        if expiry:
            try:
                datetime.strptime(expiry, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Error", "Expiry date must be YYYY-MM-DD.")
                return
        conn = database.get_connection()
        try:
            if self.product_id:
                conn.execute("""UPDATE products SET name=?,category=?,supplier_id=?,purchase_price=?,
                    sale_price=?,quantity=?,min_stock=?,unit=?,expiry_date=?,description=? WHERE id=?""",
                    (name, self.cat_var.get(), supplier_id, purchase, sale, qty, min_stock,
                     self.unit_var.get(), expiry or None, self.desc_var.get(), self.product_id))
            else:
                conn.execute("""INSERT INTO products (name,category,supplier_id,purchase_price,sale_price,
                    quantity,min_stock,unit,expiry_date,description) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (name, self.cat_var.get(), supplier_id, purchase, sale, qty, min_stock,
                     self.unit_var.get(), expiry or None, self.desc_var.get()))
            conn.commit()
        finally:
            conn.close()
        messagebox.showinfo("Saved", "Product saved successfully!")
        self.on_save()
        self.destroy()


class AddStockDialog(tk.Toplevel):
    def __init__(self, parent, product_id, on_save):
        super().__init__(parent)
        self.product_id = product_id
        self.on_save = on_save
        self.title("Add Stock")
        self.geometry("380x260")
        self.resizable(False, False)
        self.configure(bg="#f0f4f0")
        self.grab_set()
        conn = database.get_connection()
        try:
            p = conn.execute("SELECT name, quantity FROM products WHERE id=?", (product_id,)).fetchone()
        finally:
            conn.close()
        self.product_name = p["name"]
        self.current_qty = p["quantity"]
        self._build()

    def _build(self):
        tk.Label(self, text="Add Stock", font=("Georgia", 14, "bold"),
                 bg="#e65100", fg="white", pady=10).pack(fill="x")
        f = tk.Frame(self, bg="#f0f4f0", padx=30, pady=15)
        f.pack(fill="both", expand=True)
        tk.Label(f, text="Product: " + self.product_name,
                 font=("Segoe UI", 11, "bold"), bg="#f0f4f0", fg="#333").pack(anchor="w")
        tk.Label(f, text="Current Stock: " + str(self.current_qty),
                 font=("Segoe UI", 10), bg="#f0f4f0", fg="#666").pack(anchor="w", pady=(0, 10))
        tk.Label(f, text="Quantity to Add:", font=("Segoe UI", 10, "bold"), bg="#f0f4f0", fg="#333").pack(anchor="w")
        self.qty_var = tk.StringVar()
        tk.Entry(f, textvariable=self.qty_var, font=("Segoe UI", 13), relief="solid", bd=1, width=15).pack(pady=4)
        tk.Label(f, text="Purchase Price (optional):", font=("Segoe UI", 10, "bold"), bg="#f0f4f0", fg="#333").pack(anchor="w")
        self.price_var = tk.StringVar()
        tk.Entry(f, textvariable=self.price_var, font=("Segoe UI", 11), relief="solid", bd=1, width=15).pack(pady=4)
        tk.Button(f, text="Add Stock", font=("Segoe UI", 11, "bold"),
                  bg="#e65100", fg="white", relief="flat", cursor="hand2",
                  command=self.save, padx=20, pady=6).pack(pady=(12, 0))

    def save(self):
        try:
            qty = int(self.qty_var.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Enter a valid positive quantity.")
            return
        price = self.price_var.get().strip()
        conn = database.get_connection()
        try:
            conn.execute("UPDATE products SET quantity = quantity + ? WHERE id=?", (qty, self.product_id))
            conn.execute("INSERT INTO stock_purchases (product_id, quantity, purchase_price) VALUES (?,?,?)",
                         (self.product_id, qty, float(price) if price else None))
            conn.commit()
        finally:
            conn.close()
        messagebox.showinfo("Success", "Added {} units to {}.".format(qty, self.product_name))
        self.on_save()
        self.destroy()
