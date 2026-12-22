import tkinter as tk
from tkinter import ttk, messagebox
import database
from datetime import datetime

class ReportsFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f0")
        self._build_ui()
        self.generate_report()

    def _build_ui(self):
        title_bar = tk.Frame(self, bg="#00695c", pady=10)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="Reports & Analytics",
                 font=("Georgia", 15, "bold"), bg="#00695c", fg="white").pack(side="left", padx=20)

        # Controls
        ctrl = tk.Frame(self, bg="#e0f2f1", pady=8, padx=15)
        ctrl.pack(fill="x")
        tk.Label(ctrl, text="Report Type:", font=("Segoe UI", 10, "bold"), bg="#e0f2f1").pack(side="left")
        self.report_type = tk.StringVar(value="Daily Sales")
        ttk.Combobox(ctrl, textvariable=self.report_type, width=20, state="readonly",
                     values=["Daily Sales", "Monthly Sales", "Yearly Sales",
                             "Product-wise Sales", "Low Stock Report",
                             "Expiry Report", "Stock Purchase History",
                             "Customer-wise Sales"]).pack(side="left", padx=6)

        tk.Label(ctrl, text="From:", font=("Segoe UI", 10, "bold"), bg="#e0f2f1").pack(side="left", padx=(10,2))
        self.from_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-01"))
        tk.Entry(ctrl, textvariable=self.from_var, width=12, font=("Segoe UI", 10),
                 relief="solid", bd=1).pack(side="left", padx=2)
        tk.Label(ctrl, text="To:", font=("Segoe UI", 10, "bold"), bg="#e0f2f1").pack(side="left", padx=(6,2))
        self.to_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        tk.Entry(ctrl, textvariable=self.to_var, width=12, font=("Segoe UI", 10),
                 relief="solid", bd=1).pack(side="left", padx=2)

        tk.Button(ctrl, text="Generate Report", font=("Segoe UI", 10, "bold"),
                  bg="#00695c", fg="white", relief="flat", cursor="hand2",
                  command=self.generate_report, padx=12, pady=5).pack(side="left", padx=10)
        tk.Button(ctrl, text="Export CSV", font=("Segoe UI", 10, "bold"),
                  bg="#1565c0", fg="white", relief="flat", cursor="hand2",
                  command=self.export_csv, padx=12, pady=5).pack(side="left", padx=5)

        # Summary cards
        self.summary_frame = tk.Frame(self, bg="#f0f4f0")
        self.summary_frame.pack(fill="x", padx=15, pady=(10, 5))

        # Treeview
        tf = tk.Frame(self, bg="#f0f4f0")
        tf.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        self.tree = ttk.Treeview(tf, show="headings", height=20)
        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)
        self.last_rows = []
        self.last_cols = []

    def _clear_summary(self):
        for w in self.summary_frame.winfo_children():
            w.destroy()

    def _add_summary_card(self, title, value, color):
        card = tk.Frame(self.summary_frame, bg=color, padx=15, pady=10)
        card.pack(side="left", expand=True, fill="both", padx=5)
        tk.Label(card, text=str(value), font=("Georgia", 18, "bold"),
                 bg=color, fg="white").pack()
        tk.Label(card, text=title, font=("Segoe UI", 9), bg=color, fg="#ddd").pack()

    def generate_report(self):
        rtype = self.report_type.get()
        from_d = self.from_var.get().strip()
        to_d = self.to_var.get().strip()
        self._clear_summary()

        for col in self.tree["columns"]:
            self.tree.heading(col, text=col)
        for row in self.tree.get_children():
            self.tree.delete(row)

        conn = database.get_connection()
        if rtype == "Daily Sales":
            rows = conn.execute("""
                SELECT DATE(sale_date) as date,
                       COUNT(*) as transactions,
                       SUM(total_amount) as total,
                       SUM(discount) as total_discount,
                       SUM(paid_amount) as total_paid
                FROM sales WHERE DATE(sale_date) BETWEEN ? AND ?
                GROUP BY DATE(sale_date) ORDER BY date DESC""",
                (from_d, to_d)).fetchall()
            cols = ("Date", "Transactions", "Total (Rs)", "Discount (Rs)", "Paid (Rs)")
            self._set_columns(cols, [120, 100, 120, 120, 120])
            total_rev = 0
            for row in rows:
                self.tree.insert("", "end", values=(
                    row["date"], row["transactions"],
                    "Rs {:,.0f}".format(row["total"]),
                    "Rs {:,.0f}".format(row["total_discount"]),
                    "Rs {:,.0f}".format(row["total_paid"])))
                total_rev += row["total"]
            self._add_summary_card("Total Revenue", "Rs {:,.0f}".format(total_rev), "#00695c")
            self._add_summary_card("Total Transactions", str(len(rows)), "#1565c0")
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        elif rtype == "Monthly Sales":
            rows = conn.execute("""
                SELECT strftime('%Y-%m', sale_date) as month,
                       COUNT(*) as transactions,
                       SUM(total_amount) as total,
                       SUM(discount) as total_discount
                FROM sales WHERE DATE(sale_date) BETWEEN ? AND ?
                GROUP BY month ORDER BY month DESC""",
                (from_d, to_d)).fetchall()
            cols = ("Month", "Transactions", "Total (Rs)", "Discount (Rs)")
            self._set_columns(cols, [120, 120, 130, 130])
            for row in rows:
                self.tree.insert("", "end", values=(
                    row["month"], row["transactions"],
                    "Rs {:,.0f}".format(row["total"]),
                    "Rs {:,.0f}".format(row["total_discount"])))
            total = sum(r["total"] for r in rows)
            self._add_summary_card("Total Revenue", "Rs {:,.0f}".format(total), "#00695c")
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        elif rtype == "Yearly Sales":
            rows = conn.execute("""
                SELECT strftime('%Y', sale_date) as year,
                       COUNT(*) as transactions,
                       SUM(total_amount) as total
                FROM sales GROUP BY year ORDER BY year DESC""").fetchall()
            cols = ("Year", "Transactions", "Total (Rs)")
            self._set_columns(cols, [100, 120, 130])
            for row in rows:
                self.tree.insert("", "end", values=(
                    row["year"], row["transactions"],
                    "Rs {:,.0f}".format(row["total"])))
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        elif rtype == "Product-wise Sales":
            rows = conn.execute("""
                SELECT si.product_name, SUM(si.quantity) as total_qty,
                       SUM(si.total_price) as total_revenue,
                       COUNT(DISTINCT si.sale_id) as times_sold
                FROM sale_items si
                JOIN sales s ON si.sale_id = s.id
                WHERE DATE(s.sale_date) BETWEEN ? AND ?
                GROUP BY si.product_name ORDER BY total_revenue DESC""",
                (from_d, to_d)).fetchall()
            cols = ("Product", "Total Qty Sold", "Revenue (Rs)", "Times Sold")
            self._set_columns(cols, [250, 120, 130, 110])
            for row in rows:
                self.tree.insert("", "end", values=(
                    row["product_name"], row["total_qty"],
                    "Rs {:,.0f}".format(row["total_revenue"]),
                    row["times_sold"]))
            total = sum(r["total_revenue"] for r in rows)
            self._add_summary_card("Total Products Sold", str(len(rows)), "#e65100")
            self._add_summary_card("Total Revenue", "Rs {:,.0f}".format(total), "#00695c")
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        elif rtype == "Low Stock Report":
            rows = conn.execute("""
                SELECT p.name, p.category, p.quantity, p.min_stock, p.unit,
                       s.name as supplier
                FROM products p LEFT JOIN suppliers s ON p.supplier_id=s.id
                WHERE p.quantity <= p.min_stock ORDER BY p.quantity ASC""").fetchall()
            cols = ("Product", "Category", "Current Qty", "Min Stock", "Unit", "Supplier")
            self._set_columns(cols, [220, 110, 100, 100, 80, 180])
            for row in rows:
                tag = "expired" if row["quantity"] == 0 else "low_stock"
                self.tree.tag_configure("expired", background="#f8d7da")
                self.tree.tag_configure("low_stock", background="#fff3cd")
                self.tree.insert("", "end", tags=(tag,), values=(
                    row["name"], row["category"] or "",
                    row["quantity"], row["min_stock"],
                    row["unit"] or "", row["supplier"] or "-"))
            self._add_summary_card("Low Stock Items", str(len(rows)), "#e65100")
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        elif rtype == "Expiry Report":
            rows = conn.execute("""
                SELECT name, category, quantity, unit, expiry_date,
                       CASE WHEN expiry_date < date('now') THEN 'EXPIRED'
                            WHEN expiry_date <= date('now', '+30 days') THEN 'Expiring Soon'
                            ELSE 'OK' END as status
                FROM products WHERE expiry_date IS NOT NULL
                ORDER BY expiry_date ASC""").fetchall()
            cols = ("Product", "Category", "Qty", "Unit", "Expiry Date", "Status")
            self._set_columns(cols, [220, 110, 70, 80, 120, 120])
            for row in rows:
                self.tree.insert("", "end", values=(
                    row["name"], row["category"] or "",
                    row["quantity"], row["unit"] or "",
                    row["expiry_date"], row["status"]))
            expired = sum(1 for r in rows if r["status"] == "EXPIRED")
            soon = sum(1 for r in rows if r["status"] == "Expiring Soon")
            self._add_summary_card("Expired", str(expired), "#c62828")
            self._add_summary_card("Expiring Soon", str(soon), "#e65100")
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        elif rtype == "Stock Purchase History":
            rows = conn.execute("""
                SELECT p.name, sp.quantity, sp.purchase_price,
                       s.name as supplier, sp.purchase_date, sp.notes
                FROM stock_purchases sp
                JOIN products p ON sp.product_id=p.id
                LEFT JOIN suppliers s ON sp.supplier_id=s.id
                ORDER BY sp.purchase_date DESC""").fetchall()
            cols = ("Product", "Qty", "Purchase Price", "Supplier", "Date", "Notes")
            self._set_columns(cols, [220, 70, 120, 180, 150, 150])
            for row in rows:
                self.tree.insert("", "end", values=(
                    row["name"], row["quantity"],
                    "Rs {:,.0f}".format(row["purchase_price"]) if row["purchase_price"] else "-",
                    row["supplier"] or "-",
                    str(row["purchase_date"])[:16], row["notes"] or ""))
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        elif rtype == "Customer-wise Sales":
            rows = conn.execute("""
                SELECT customer_name, COUNT(*) as transactions,
                       SUM(total_amount) as total, SUM(discount) as discount
                FROM sales WHERE customer_name IS NOT NULL
                GROUP BY customer_name ORDER BY total DESC""").fetchall()
            cols = ("Customer", "Transactions", "Total (Rs)", "Discount (Rs)")
            self._set_columns(cols, [250, 120, 130, 120])
            for row in rows:
                self.tree.insert("", "end", values=(
                    row["customer_name"], row["transactions"],
                    "Rs {:,.0f}".format(row["total"]),
                    "Rs {:,.0f}".format(row["discount"])))
            self.last_rows = [dict(r) for r in rows]
            self.last_cols = cols

        conn.close()

    def _set_columns(self, cols, widths):
        self.tree["columns"] = cols
        self.tree["show"] = "headings"
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, minwidth=50)

    def export_csv(self):
        if not self.last_rows:
            messagebox.showwarning("No Data", "Generate a report first.")
            return
        from tkinter import filedialog
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=self.report_type.get().replace(" ", "_") + "_report.csv")
        if not filename:
            return
        import csv
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.last_rows[0].keys() if self.last_rows else [])
            writer.writeheader()
            writer.writerows(self.last_rows)
        messagebox.showinfo("Exported", "Report exported to:\n" + filename)
