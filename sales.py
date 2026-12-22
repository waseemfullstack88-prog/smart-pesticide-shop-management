import tkinter as tk
from tkinter import ttk, messagebox
import database
from datetime import datetime
import random

class SalesFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f0")
        self._build_ui()
        self.load_sales()

    def _build_ui(self):
        title_bar = tk.Frame(self, bg="#c62828", pady=10)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="Sales & Billing",
                 font=("Georgia", 15, "bold"), bg="#c62828", fg="white").pack(side="left", padx=20)

        bar = tk.Frame(self, bg="#ffebee", pady=8, padx=15)
        bar.pack(fill="x")

        tk.Label(bar, text="Search:", font=("Segoe UI", 10, "bold"), bg="#ffebee").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self.load_sales())
        tk.Entry(bar, textvariable=self.search_var, font=("Segoe UI", 11),
                 width=22, relief="solid", bd=1).pack(side="left", padx=6)

        tk.Label(bar, text="From:", font=("Segoe UI", 10, "bold"), bg="#ffebee").pack(side="left", padx=(8,2))
        self.from_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-01"))
        tk.Entry(bar, textvariable=self.from_var, width=12, font=("Segoe UI", 10),
                 relief="solid", bd=1).pack(side="left", padx=2)
        tk.Label(bar, text="To:", font=("Segoe UI", 10, "bold"), bg="#ffebee").pack(side="left", padx=(6,2))
        self.to_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        tk.Entry(bar, textvariable=self.to_var, width=12, font=("Segoe UI", 10),
                 relief="solid", bd=1).pack(side="left", padx=2)
        tk.Button(bar, text="Filter", font=("Segoe UI", 9, "bold"), bg="#c62828", fg="white",
                  relief="flat", cursor="hand2", command=self.load_sales, padx=10, pady=4).pack(side="left", padx=5)

        for text, cmd, color in [("New Sale", self.new_sale, "#4caf50"),
                                  ("View Invoice", self.view_invoice, "#1976d2"),
                                  ("Delete", self.delete_sale, "#d32f2f")]:
            tk.Button(bar, text=text, font=("Segoe UI", 9, "bold"), bg=color, fg="white",
                      relief="flat", cursor="hand2", command=cmd, padx=10, pady=4).pack(side="right", padx=3)

        tf = tk.Frame(self, bg="#f0f4f0")
        tf.pack(fill="both", expand=True, padx=15, pady=10)
        cols = ("ID", "Invoice No", "Customer", "Total (Rs)", "Discount (Rs)", "Paid (Rs)", "Date")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
        for col, w in zip(cols, [50, 140, 200, 110, 110, 110, 160]):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.view_invoice())

        # Summary bar
        self.summary_var = tk.StringVar()
        tk.Label(self, textvariable=self.summary_var, font=("Segoe UI", 10, "bold"),
                 bg="#ffebee", fg="#c62828", anchor="w", padx=15, pady=5).pack(fill="x")

    def load_sales(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        search = self.search_var.get().strip()
        from_d = self.from_var.get().strip()
        to_d = self.to_var.get().strip()
        conn = database.get_connection()
        try:
            query = "SELECT * FROM sales WHERE 1=1"
            params = []
            if search:
                query += " AND (invoice_no LIKE ? OR customer_name LIKE ?)"
                params += [f"%{search}%", f"%{search}%"]
            if from_d:
                query += " AND DATE(sale_date) >= ?"
                params.append(from_d)
            if to_d:
                query += " AND DATE(sale_date) <= ?"
                params.append(to_d)
            query += " ORDER BY id DESC"
            rows = conn.execute(query, params).fetchall()
            total = sum(r["total_amount"] for r in rows)
        finally:
            conn.close()
        for row in rows:
            self.tree.insert("", "end", values=(
                row["id"], row["invoice_no"],
                row["customer_name"] or "Walk-in Customer",
                "Rs {:,.0f}".format(row["total_amount"]),
                "Rs {:,.0f}".format(row["discount"]),
                "Rs {:,.0f}".format(row["paid_amount"]),
                row["sale_date"][:16]))
        self.summary_var.set(
            "  Total Records: {}   |   Total Revenue: Rs {:,.0f}".format(len(rows), total))

    def _get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a sale first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def new_sale(self):
        NewSaleWindow(self, self.load_sales)

    def view_invoice(self):
        sid = self._get_selected_id()
        if sid:
            InvoiceWindow(self, sid)

    def delete_sale(self):
        sid = self._get_selected_id()
        if not sid:
            return
        if messagebox.askyesno("Confirm", "Delete this sale? Stock will NOT be restored."):
            conn = database.get_connection()
            try:
                conn.execute("DELETE FROM sale_items WHERE sale_id=?", (sid,))
                conn.execute("DELETE FROM sales WHERE id=?", (sid,))
                conn.commit()
            finally:
                conn.close()
            self.load_sales()


class NewSaleWindow(tk.Toplevel):
    def __init__(self, parent, on_save):
        super().__init__(parent)
        self.on_save = on_save
        self.title("New Sale / Billing")
        self.geometry("950x680")
        self.configure(bg="#f0f4f0")
        self.grab_set()
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry("950x680+{}+{}".format((sw-950)//2, (sh-680)//2))
        self.cart_items = []
        self._build()
        self._gen_invoice_no()

    def _gen_invoice_no(self):
        inv = "INV-{}-{:04d}".format(datetime.now().strftime("%Y%m%d"), random.randint(1, 9999))
        self.invoice_var.set(inv)

    def _build(self):
        tk.Label(self, text="New Sale / Billing", font=("Georgia", 14, "bold"),
                 bg="#c62828", fg="white", pady=10).pack(fill="x")

        main = tk.Frame(self, bg="#f0f4f0")
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # Left: product search + add
        left = tk.LabelFrame(main, text=" Add Products to Cart ", font=("Segoe UI", 10, "bold"),
                              bg="#f0f4f0", fg="#333", padx=10, pady=10)
        left.pack(side="left", fill="both", expand=True, padx=(0, 5))

        # Invoice and customer
        top_info = tk.Frame(left, bg="#f0f4f0")
        top_info.pack(fill="x", pady=(0, 8))
        tk.Label(top_info, text="Invoice No:", font=("Segoe UI", 9, "bold"), bg="#f0f4f0").grid(row=0, column=0, sticky="w", padx=2)
        self.invoice_var = tk.StringVar()
        tk.Entry(top_info, textvariable=self.invoice_var, width=20,
                 font=("Segoe UI", 9), relief="solid", bd=1).grid(row=0, column=1, padx=4)
        tk.Label(top_info, text="Customer:", font=("Segoe UI", 9, "bold"), bg="#f0f4f0").grid(row=0, column=2, sticky="w", padx=(10,2))
        self.customer_var = tk.StringVar(value="Walk-in Customer")
        conn = database.get_connection()
        try:
            customers = conn.execute("SELECT id, name FROM customers ORDER BY name").fetchall()
        finally:
            conn.close()
        self.customer_map = {"Walk-in Customer": None}
        cnames = ["Walk-in Customer"] + [c["name"] for c in customers]
        for c in customers:
            self.customer_map[c["name"]] = c["id"]
        ttk.Combobox(top_info, textvariable=self.customer_var, values=cnames,
                     width=22, state="readonly").grid(row=0, column=3, padx=4)

        # Product search
        ps_frame = tk.Frame(left, bg="#e8f5e9", pady=6, padx=6, relief="solid", bd=1)
        ps_frame.pack(fill="x", pady=(0, 8))
        tk.Label(ps_frame, text="Search Product:", font=("Segoe UI", 9, "bold"), bg="#e8f5e9").pack(side="left")
        self.prod_search_var = tk.StringVar()
        self.prod_search_var.trace("w", lambda *a: self._search_products())
        tk.Entry(ps_frame, textvariable=self.prod_search_var, width=25,
                 font=("Segoe UI", 10), relief="solid", bd=1).pack(side="left", padx=6)
        tk.Label(ps_frame, text="Qty:", font=("Segoe UI", 9, "bold"), bg="#e8f5e9").pack(side="left", padx=(8,2))
        self.sel_qty_var = tk.StringVar(value="1")
        tk.Entry(ps_frame, textvariable=self.sel_qty_var, width=6,
                 font=("Segoe UI", 10), relief="solid", bd=1).pack(side="left", padx=2)
        tk.Button(ps_frame, text="Add to Cart", font=("Segoe UI", 9, "bold"),
                  bg="#4caf50", fg="white", relief="flat", cursor="hand2",
                  command=self._add_to_cart, padx=8, pady=3).pack(side="left", padx=6)

        # Product list
        pf = tk.Frame(left, bg="#f0f4f0")
        pf.pack(fill="both", expand=True)
        pcols = ("ID", "Name", "Category", "Price", "Stock")
        self.prod_tree = ttk.Treeview(pf, columns=pcols, show="headings", height=12)
        for col, w in zip(pcols, [40, 200, 100, 90, 70]):
            self.prod_tree.heading(col, text=col)
            self.prod_tree.column(col, width=w)
        vsb = ttk.Scrollbar(pf, orient="vertical", command=self.prod_tree.yview)
        self.prod_tree.configure(yscrollcommand=vsb.set)
        self.prod_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.prod_tree.bind("<Double-1>", lambda e: self._add_to_cart())
        self._search_products()

        # Right: Cart
        right = tk.LabelFrame(main, text=" Cart ", font=("Segoe UI", 10, "bold"),
                               bg="#f0f4f0", fg="#333", padx=10, pady=10, width=380)
        right.pack(side="right", fill="both", padx=(5, 0))
        right.pack_propagate(False)

        cart_tree_frame = tk.Frame(right, bg="#f0f4f0")
        cart_tree_frame.pack(fill="both", expand=True)

        cart_cols = ("Product", "Qty", "Price", "Total")
        self.cart_tree = ttk.Treeview(cart_tree_frame, columns=cart_cols, show="headings", height=14)
        for col, w in zip(cart_cols, [160, 50, 80, 80]):
            self.cart_tree.heading(col, text=col)
            self.cart_tree.column(col, width=w)
        vsb2 = ttk.Scrollbar(cart_tree_frame, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=vsb2.set)
        self.cart_tree.pack(side="left", fill="both", expand=True)
        vsb2.pack(side="right", fill="y")

        tk.Button(right, text="Remove Selected", font=("Segoe UI", 9), bg="#d32f2f", fg="white",
                  relief="flat", cursor="hand2", command=self._remove_from_cart).pack(fill="x", pady=(5, 0))

        # Total
        self.subtotal_label = tk.Label(right, text="Total: Rs 0", font=("Segoe UI", 13, "bold"), bg="#f0f4f0", anchor="e")
        self.subtotal_label.pack(fill="x", pady=15)

        tk.Button(right, text="PROCEED TO FINALIZE", font=("Segoe UI", 12, "bold"),
                  bg="#1976d2", fg="white", relief="flat", cursor="hand2",
                  command=self.open_checkout, pady=10).pack(fill="x", pady=(10, 0))

    def _search_products(self):
        for row in self.prod_tree.get_children():
            self.prod_tree.delete(row)
        search = self.prod_search_var.get().strip()
        conn = database.get_connection()
        try:
            query = "SELECT id, name, category, sale_price, quantity FROM products WHERE quantity > 0"
            params = []
            if search:
                query += " AND (name LIKE ? OR category LIKE ?)"
                params += [f"%{search}%", f"%{search}%"]
            query += " ORDER BY name"
            rows = conn.execute(query, params).fetchall()
        finally:
            conn.close()
        for row in rows:
            self.prod_tree.insert("", "end", values=(
                row["id"], row["name"], row["category"] or "",
                "Rs {:,.0f}".format(row["sale_price"]), row["quantity"]))

    def _add_to_cart(self):
        sel = self.prod_tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a product.")
            return
        vals = self.prod_tree.item(sel[0])["values"]
        pid, pname = vals[0], vals[1]
        price_str = str(vals[3]).replace("Rs ", "").replace(",", "")
        price = float(price_str)
        stock = int(vals[4])
        try:
            qty = int(self.sel_qty_var.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Enter a valid quantity.")
            return
        # Check existing cart
        for item in self.cart_items:
            if item["id"] == pid:
                new_qty = item["qty"] + qty
                if new_qty > stock:
                    messagebox.showerror("Error", "Not enough stock. Available: " + str(stock))
                    return
                item["qty"] = new_qty
                item["total"] = round(item["qty"] * item["price"], 2)
                self._refresh_cart()
                return
        if qty > stock:
            messagebox.showerror("Error", "Not enough stock. Available: " + str(stock))
            return
        self.cart_items.append({"id": pid, "name": pname, "qty": qty,
                                  "price": price, "total": round(qty * price, 2)})
        self._refresh_cart()

    def _remove_from_cart(self):
        sel = self.cart_tree.selection()
        if not sel:
            return
        idx = self.cart_tree.index(sel[0])
        if 0 <= idx < len(self.cart_items):
            self.cart_items.pop(idx)
        self._refresh_cart()

    def _refresh_cart(self):
        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)
        for item in self.cart_items:
            self.cart_tree.insert("", "end", values=(
                item["name"], item["qty"],
                "Rs {:,.0f}".format(item["price"]),
                "Rs {:,.0f}".format(item["total"])))
        self._update_totals()

    def _update_totals(self):
        subtotal = sum(i["total"] for i in self.cart_items)
        self.subtotal_label.config(text="Total: Rs {:,.0f}".format(subtotal))

    def open_checkout(self):
        if not self.cart_items:
            messagebox.showwarning("Empty Cart", "Add products to cart first.")
            return
        inv_no = self.invoice_var.get().strip()
        if not inv_no:
            messagebox.showerror("Error", "Invoice number is required.")
            return
        subtotal = sum(i["total"] for i in self.cart_items)
        customer_name = self.customer_var.get()
        customer_id = self.customer_map.get(customer_name)
        
        CheckoutDialog(self, inv_no, customer_id, customer_name, subtotal, self.cart_items, self.on_save)

class CheckoutDialog(tk.Toplevel):
    def __init__(self, parent, inv_no, customer_id, customer_name, subtotal, cart_items, on_save):
        super().__init__(parent)
        self.parent_window = parent
        self.inv_no = inv_no
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.subtotal = subtotal
        self.cart_items = cart_items
        self.on_save = on_save
        
        self.title("Finalize Sale")
        self.geometry("400x500")
        self.configure(bg="#f0f4f0")
        self.grab_set()
        
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry("400x500+{}+{}".format((sw-400)//2, (sh-500)//2))
        
        self._build()

    def _build(self):
        tk.Label(self, text="Checkout", font=("Georgia", 14, "bold"),
                 bg="#1976d2", fg="white", pady=10).pack(fill="x")
                 
        main = tk.Frame(self, bg="#f0f4f0", padx=30, pady=20)
        main.pack(fill="both", expand=True)
        
        tk.Label(main, text="Invoice No: " + self.inv_no, font=("Segoe UI", 10), bg="#f0f4f0").pack(anchor="w")
        tk.Label(main, text="Customer: " + self.customer_name, font=("Segoe UI", 10), bg="#f0f4f0").pack(anchor="w", pady=(0, 15))
        
        tk.Label(main, text="Subtotal (Rs):", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").pack(anchor="w")
        tk.Label(main, text="{:,.0f}".format(self.subtotal), font=("Segoe UI", 11), bg="#f0f4f0").pack(anchor="w", pady=(0, 10))
        
        tk.Label(main, text="Discount (Rs):", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").pack(anchor="w")
        self.discount_var = tk.StringVar(value="0")
        self.discount_var.trace("w", lambda *a: self._update_totals())
        tk.Entry(main, textvariable=self.discount_var, font=("Segoe UI", 11), relief="solid", bd=1).pack(fill="x", pady=2)
        
        tk.Frame(main, bg="#ccc", height=1).pack(fill="x", pady=10)
        
        self.total_label = tk.Label(main, text="TOTAL: Rs {:,.0f}".format(self.subtotal), font=("Segoe UI", 13, "bold"), bg="#f0f4f0", fg="#c62828")
        self.total_label.pack(anchor="w", pady=(0, 10))
        
        tk.Label(main, text="Amount Paid (Rs):", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").pack(anchor="w")
        self.paid_var = tk.StringVar(value="0")
        self.paid_var.trace("w", lambda *a: self._update_totals())
        tk.Entry(main, textvariable=self.paid_var, font=("Segoe UI", 11), relief="solid", bd=1).pack(fill="x", pady=2)
        
        self.balance_label = tk.Label(main, text="Balance: Rs 0", font=("Segoe UI", 10, "bold"), bg="#f0f4f0", fg="#555")
        self.balance_label.pack(anchor="w", pady=5)
        
        tk.Button(main, text="COMPLETE SALE", font=("Segoe UI", 12, "bold"),
                  bg="#2d5a1b", fg="white", relief="flat", cursor="hand2",
                  command=self.complete_sale, pady=10).pack(fill="x", pady=(20, 0))

    def _update_totals(self):
        try:
            discount = float(self.discount_var.get() or 0)
        except ValueError:
            discount = 0
            
        total = max(0, self.subtotal - discount)
        self.total_label.config(text="TOTAL: Rs {:,.0f}".format(total))
        
        try:
            paid = float(self.paid_var.get() or 0)
        except ValueError:
            paid = 0
            
        balance = paid - total
        if balance < 0:
            self.balance_label.config(text="Lease / Credit: Rs {:,.0f}".format(abs(balance)), fg="#d32f2f")
        else:
            self.balance_label.config(text="Change to Return: Rs {:,.0f}".format(balance), fg="#2d5a1b")

    def complete_sale(self):
        try:
            discount = float(self.discount_var.get() or 0)
            paid = float(self.paid_var.get() or 0)
        except ValueError:
            messagebox.showerror("Error", "Invalid discount or paid amount.", parent=self)
            return
            
        total = max(0, self.subtotal - discount)
        balance = paid - total
        
        if balance < 0 and self.customer_name == "Walk-in Customer":
            messagebox.showerror("Error", "Lease (credit) is only available for registered customers. Walk-in customers must pay the full amount.", parent=self)
            return

        conn = database.get_connection()
        sale_id = None
        try:
            existing = conn.execute("SELECT id FROM sales WHERE invoice_no=?", (self.inv_no,)).fetchone()
            if existing:
                messagebox.showerror("Error", "Invoice number already exists. Close and generate a new one.", parent=self)
                return
            cur = conn.cursor()
            cur.execute("""INSERT INTO sales (invoice_no, customer_id, customer_name,
                total_amount, discount, paid_amount) VALUES (?,?,?,?,?,?)""",
                (self.inv_no, self.customer_id, self.customer_name, total, discount, paid))
            sale_id = cur.lastrowid
            for item in self.cart_items:
                cur.execute("""INSERT INTO sale_items (sale_id, product_id, product_name,
                    quantity, unit_price, total_price) VALUES (?,?,?,?,?,?)""",
                    (sale_id, item["id"], item["name"], item["qty"], item["price"], item["total"]))
                cur.execute("UPDATE products SET quantity = quantity - ? WHERE id=?",
                             (item["qty"], item["id"]))
            conn.commit()
        except Exception as e:
            messagebox.showerror("Error", "Failed to save sale: " + str(e), parent=self)
            sale_id = None
        finally:
            conn.close()
        if sale_id is not None:
            messagebox.showinfo("Sale Complete",
                                "Sale completed!\nInvoice: {}\nTotal: Rs {:,.0f}".format(self.inv_no, total), parent=self.parent_window)
            self.on_save()
            self.parent_window.destroy()
            InvoiceWindow(None, sale_id)
            self.destroy()


class InvoiceWindow(tk.Toplevel):
    def __init__(self, parent, sale_id):
        super().__init__(parent)
        self.sale_id = sale_id
        self.title("Invoice")
        self.geometry("620x700")
        self.configure(bg="white")
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry("620x700+{}+{}".format((sw-620)//2, (sh-700)//2))
        self._build()

    def _build(self):
        conn = database.get_connection()
        try:
            sale = conn.execute("SELECT * FROM sales WHERE id=?", (self.sale_id,)).fetchone()
            items = conn.execute(
                "SELECT * FROM sale_items WHERE sale_id=?", (self.sale_id,)).fetchall()
        finally:
            conn.close()
        if not sale:
            tk.Label(self, text="Invoice not found.", font=("Segoe UI", 12)).pack(pady=20)
            return

        canvas = tk.Canvas(self, bg="white")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        frame = tk.Frame(canvas, bg="white")
        frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Invoice content
        tk.Frame(frame, bg="#2d5a1b", height=8).pack(fill="x")
        header = tk.Frame(frame, bg="#2d5a1b", pady=15)
        header.pack(fill="x")
        shop_name = database.get_setting("shop_name", "Smart Pesticide Shop")
        shop_addr = database.get_setting("shop_addr", "Lahore, Punjab, Pakistan")
        shop_phone = database.get_setting("shop_phone", "0300-0000000")
        
        tk.Label(header, text=shop_name, font=("Georgia", 20, "bold"),
                 bg="#2d5a1b", fg="white").pack()
        tk.Label(header, text=shop_addr, font=("Segoe UI", 10),
                 bg="#2d5a1b", fg="#c8e6c9").pack()
        tk.Label(header, text=f"Ph: {shop_phone}", font=("Segoe UI", 10),
                 bg="#2d5a1b", fg="#c8e6c9").pack()

        inv_info = tk.Frame(frame, bg="white", padx=30, pady=15)
        inv_info.pack(fill="x")
        tk.Frame(inv_info, bg="#ddd", height=1).pack(fill="x", pady=(0, 10))

        info_row = tk.Frame(inv_info, bg="white")
        info_row.pack(fill="x")
        left_info = tk.Frame(info_row, bg="white")
        left_info.pack(side="left", fill="both", expand=True)
        right_info = tk.Frame(info_row, bg="white")
        right_info.pack(side="right", fill="both", expand=True)

        def info_lbl(parent, label, value):
            r = tk.Frame(parent, bg="white")
            r.pack(fill="x", pady=1)
            tk.Label(r, text=label, font=("Segoe UI", 10, "bold"),
                     bg="white", fg="#555", width=16, anchor="w").pack(side="left")
            tk.Label(r, text=value, font=("Segoe UI", 10),
                     bg="white", fg="#111", anchor="w").pack(side="left")

        info_lbl(left_info, "Invoice No:", sale["invoice_no"])
        info_lbl(left_info, "Date:", sale["sale_date"][:16])
        info_lbl(right_info, "Customer:", sale["customer_name"] or "Walk-in")

        tk.Frame(inv_info, bg="#ddd", height=1).pack(fill="x", pady=(10, 0))

        # Items table
        tbl = tk.Frame(frame, bg="white", padx=30)
        tbl.pack(fill="x", pady=10)
        headers = ["#", "Product", "Qty", "Unit Price", "Total"]
        widths = [30, 220, 60, 100, 100]
        header_row = tk.Frame(tbl, bg="#2d5a1b")
        header_row.pack(fill="x")
        for h, w in zip(headers, widths):
            tk.Label(header_row, text=h, font=("Segoe UI", 9, "bold"),
                     bg="#2d5a1b", fg="white", width=w//7, anchor="w", pady=6, padx=4).pack(side="left")

        for i, item in enumerate(items):
            bg = "#f9f9f9" if i % 2 == 0 else "white"
            row = tk.Frame(tbl, bg=bg)
            row.pack(fill="x")
            vals = [str(i+1), item["product_name"], str(item["quantity"]),
                    "Rs {:,.0f}".format(item["unit_price"]),
                    "Rs {:,.0f}".format(item["total_price"])]
            for v, w in zip(vals, widths):
                tk.Label(row, text=v, font=("Segoe UI", 9), bg=bg,
                         fg="#333", width=w//7, anchor="w", pady=5, padx=4).pack(side="left")

        # Totals
        totals = tk.Frame(frame, bg="white", padx=30, pady=10)
        totals.pack(fill="x")
        tk.Frame(totals, bg="#ddd", height=1).pack(fill="x", pady=(0, 6))
        subtotal = sum(i["total_price"] for i in items)

        def total_row(label, value, bold=False, color="#333"):
            r = tk.Frame(totals, bg="white")
            r.pack(fill="x")
            font = ("Segoe UI", 11, "bold") if bold else ("Segoe UI", 10)
            tk.Label(r, text=label, font=font, bg="white", fg=color, anchor="e").pack(side="left", fill="x", expand=True)
            tk.Label(r, text=value, font=font, bg="white", fg=color, width=14, anchor="e").pack(side="right")

        total_row("Subtotal:", "Rs {:,.0f}".format(subtotal))
        total_row("Discount:", "Rs {:,.0f}".format(sale["discount"]))
        tk.Frame(totals, bg="#2d5a1b", height=2).pack(fill="x", pady=4)
        total_row("TOTAL:", "Rs {:,.0f}".format(sale["total_amount"]), bold=True, color="#2d5a1b")
        total_row("Amount Paid:", "Rs {:,.0f}".format(sale["paid_amount"]))
        balance = sale["paid_amount"] - sale["total_amount"]
        total_row("Balance:", "Rs {:,.0f}".format(balance), color="#c62828" if balance < 0 else "#2d5a1b")

        # Footer
        footer = tk.Frame(frame, bg="#f5f5f5", pady=12, padx=30)
        footer.pack(fill="x", pady=10)
        tk.Label(footer, text="Thank you for your business!",
                 font=("Georgia", 11, "italic"), bg="#f5f5f5", fg="#555").pack()
        tk.Label(footer, text="All sales are final. Expired products cannot be returned.",
                 font=("Segoe UI", 8), bg="#f5f5f5", fg="#999").pack()

        tk.Button(frame, text="Print Invoice", font=("Segoe UI", 11, "bold"),
                  bg="#1976d2", fg="white", relief="flat", cursor="hand2",
                  command=self._print, padx=30, pady=8).pack(pady=10)

    def _print(self):
        messagebox.showinfo("Print", "To print: Press Ctrl+P or use your system's print dialog.\n\nFor PDF export, use 'Print to PDF' option in the print dialog.")
