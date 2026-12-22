import tkinter as tk
from tkinter import ttk
import database
from datetime import datetime, timedelta

class DashboardFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f0")
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Title
        title_bar = tk.Frame(self, bg="#2d5a1b", pady=12)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="📊  Dashboard — Overview", font=("Georgia", 16, "bold"),
                 bg="#2d5a1b", fg="white").pack(side="left", padx=20)

        refresh_btn = tk.Button(title_bar, text="🔄 Refresh", font=("Segoe UI", 10),
                                bg="#4caf50", fg="white", relief="flat", cursor="hand2",
                                command=self.refresh, padx=10, pady=4)
        refresh_btn.pack(side="right", padx=20)

        # Stats cards row
        self.cards_frame = tk.Frame(self, bg="#f0f4f0", pady=15)
        self.cards_frame.pack(fill="x", padx=20)

        # Alerts area
        alerts_outer = tk.Frame(self, bg="#f0f4f0", padx=20, pady=5)
        alerts_outer.pack(fill="both", expand=True)

        left_col = tk.Frame(alerts_outer, bg="#f0f4f0")
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right_col = tk.Frame(alerts_outer, bg="#f0f4f0")
        right_col.pack(side="right", fill="both", expand=True, padx=(8, 0))

        # Low stock section
        ls_label = tk.Label(left_col, text="⚠️  Low Stock Alerts", font=("Segoe UI", 12, "bold"),
                            bg="#fff3cd", fg="#856404", anchor="w", padx=10, pady=6)
        ls_label.pack(fill="x")
        self.low_stock_frame = tk.Frame(left_col, bg="white", relief="solid", bd=1)
        self.low_stock_frame.pack(fill="both", expand=True)

        # Expiry section
        exp_label = tk.Label(right_col, text="🗓️  Expiry Alerts (Next 60 Days)", font=("Segoe UI", 12, "bold"),
                             bg="#f8d7da", fg="#721c24", anchor="w", padx=10, pady=6)
        exp_label.pack(fill="x")
        self.expiry_frame = tk.Frame(right_col, bg="white", relief="solid", bd=1)
        self.expiry_frame.pack(fill="both", expand=True)

        # Recent Sales
        rs_label = tk.Label(self, text="🧾  Recent Sales", font=("Segoe UI", 12, "bold"),
                            bg="#d1ecf1", fg="#0c5460", anchor="w", padx=10, pady=6)
        rs_label.pack(fill="x", padx=20, pady=(10, 0))
        self.recent_sales_frame = tk.Frame(self, bg="white", relief="solid", bd=1, height=130)
        self.recent_sales_frame.pack(fill="x", padx=20, pady=(0, 15))
        self.recent_sales_frame.pack_propagate(False)

    def _make_card(self, parent, title, value, color, icon):
        card = tk.Frame(parent, bg=color, padx=18, pady=14, relief="flat")
        card.pack(side="left", expand=True, fill="both", padx=6)
        tk.Label(card, text=icon, font=("Segoe UI Emoji", 22), bg=color, fg="white").pack()
        tk.Label(card, text=str(value), font=("Georgia", 22, "bold"), bg=color, fg="white").pack()
        tk.Label(card, text=title, font=("Segoe UI", 9), bg=color, fg="#ddeedd").pack()

    def refresh(self):
        # Clear cards
        for w in self.cards_frame.winfo_children():
            w.destroy()

        conn = database.get_connection()
        try:
            cur = conn.cursor()

            cur.execute("SELECT COUNT(*) as c FROM products")
            total_products = cur.fetchone()["c"]

            cur.execute("SELECT COUNT(*) as c FROM suppliers")
            total_suppliers = cur.fetchone()["c"]

            cur.execute("SELECT COUNT(*) as c FROM customers")
            total_customers = cur.fetchone()["c"]

            today = datetime.now().strftime("%Y-%m-%d")
            cur.execute("SELECT COALESCE(SUM(total_amount),0) as t FROM sales WHERE DATE(sale_date)=?", (today,))
            today_sales = cur.fetchone()["t"]

            cur.execute("SELECT COALESCE(SUM(total_amount),0) as t FROM sales WHERE strftime('%Y-%m', sale_date)=strftime('%Y-%m','now')")
            month_sales = cur.fetchone()["t"]

            cur.execute("SELECT COUNT(*) as c FROM products WHERE quantity <= min_stock")
            low_stock = cur.fetchone()["c"]

            self._make_card(self.cards_frame, "Total Products", total_products, "#2d5a1b", "🌿")
            self._make_card(self.cards_frame, "Suppliers", total_suppliers, "#1565c0", "🏭")
            self._make_card(self.cards_frame, "Customers", total_customers, "#6a1b9a", "👥")
            self._make_card(self.cards_frame, "Today's Sales (Rs)", f"{today_sales:,.0f}", "#c62828", "💰")
            self._make_card(self.cards_frame, "Month Sales (Rs)", f"{month_sales:,.0f}", "#00695c", "📈")
            self._make_card(self.cards_frame, "Low Stock Items", low_stock, "#e65100", "⚠️")

            # Low stock list
            for w in self.low_stock_frame.winfo_children():
                w.destroy()
            cur.execute("SELECT name, quantity, min_stock, unit FROM products WHERE quantity <= min_stock ORDER BY quantity ASC")
            rows = cur.fetchall()
            if rows:
                cols = tk.Frame(self.low_stock_frame, bg="#f8f9fa")
                cols.pack(fill="x", padx=5, pady=3)
                for lbl, w in [("Product", 200), ("Qty", 60), ("Min", 60), ("Unit", 60)]:
                    tk.Label(cols, text=lbl, font=("Segoe UI", 9, "bold"), bg="#f8f9fa",
                             fg="#333", width=w//8, anchor="w").pack(side="left", padx=4)
                for row in rows:
                    r = tk.Frame(self.low_stock_frame, bg="white")
                    r.pack(fill="x", padx=5, pady=1)
                    color = "#dc3545" if row["quantity"] == 0 else "#fd7e14"
                    tk.Label(r, text=row["name"], font=("Segoe UI", 9), bg="white",
                             fg=color, anchor="w", width=25).pack(side="left", padx=4)
                    tk.Label(r, text=str(row["quantity"]), font=("Segoe UI", 9, "bold"),
                             bg="white", fg=color, width=6).pack(side="left")
                    tk.Label(r, text=str(row["min_stock"]), font=("Segoe UI", 9),
                             bg="white", fg="#666", width=6).pack(side="left")
                    tk.Label(r, text=row["unit"], font=("Segoe UI", 9), bg="white",
                             fg="#666", width=8).pack(side="left")
            else:
                tk.Label(self.low_stock_frame, text="✅ All products have sufficient stock.",
                         font=("Segoe UI", 10), bg="white", fg="#28a745", pady=20).pack()

            # Expiry alerts
            for w in self.expiry_frame.winfo_children():
                w.destroy()
            limit_date = (datetime.now() + timedelta(days=60)).strftime("%Y-%m-%d")
            cur.execute("""SELECT name, quantity, unit, expiry_date FROM products
                           WHERE expiry_date IS NOT NULL AND expiry_date <= ? ORDER BY expiry_date ASC""",
                        (limit_date,))
            exp_rows = cur.fetchall()
            if exp_rows:
                cols2 = tk.Frame(self.expiry_frame, bg="#f8f9fa")
                cols2.pack(fill="x", padx=5, pady=3)
                for lbl in ["Product", "Qty", "Unit", "Expiry Date"]:
                    tk.Label(cols2, text=lbl, font=("Segoe UI", 9, "bold"), bg="#f8f9fa",
                             fg="#333", anchor="w", width=14).pack(side="left", padx=4)
                for row in exp_rows:
                    r = tk.Frame(self.expiry_frame, bg="white")
                    r.pack(fill="x", padx=5, pady=1)
                    exp_dt = datetime.strptime(row["expiry_date"], "%Y-%m-%d")
                    is_expired = exp_dt < datetime.now()
                    color = "#dc3545" if is_expired else "#fd7e14"
                    status = " (EXPIRED)" if is_expired else ""
                    tk.Label(r, text=row["name"], font=("Segoe UI", 9), bg="white",
                             fg=color, anchor="w", width=18).pack(side="left", padx=4)
                    tk.Label(r, text=str(row["quantity"]), font=("Segoe UI", 9),
                             bg="white", fg=color, width=5).pack(side="left")
                    tk.Label(r, text=row["unit"], font=("Segoe UI", 9),
                             bg="white", fg="#666", width=8).pack(side="left")
                    tk.Label(r, text=row["expiry_date"] + status, font=("Segoe UI", 9, "bold"),
                             bg="white", fg=color, width=18).pack(side="left")
            else:
                tk.Label(self.expiry_frame, text="✅ No products expiring within 60 days.",
                         font=("Segoe UI", 10), bg="white", fg="#28a745", pady=20).pack()

            # Recent sales
            for w in self.recent_sales_frame.winfo_children():
                w.destroy()
            cur.execute("""SELECT invoice_no, customer_name, total_amount, sale_date
                           FROM sales ORDER BY id DESC LIMIT 6""")
            sale_rows = cur.fetchall()
            if sale_rows:
                hdr = tk.Frame(self.recent_sales_frame, bg="#e9ecef")
                hdr.pack(fill="x", padx=5, pady=2)
                for lbl, w in [("Invoice No", 15), ("Customer", 20), ("Amount (Rs)", 14), ("Date", 20)]:
                    tk.Label(hdr, text=lbl, font=("Segoe UI", 9, "bold"), bg="#e9ecef",
                             fg="#333", width=w, anchor="w").pack(side="left", padx=4)
                for row in sale_rows:
                    r = tk.Frame(self.recent_sales_frame, bg="white")
                    r.pack(fill="x", padx=5, pady=1)
                    tk.Label(r, text=row["invoice_no"], font=("Segoe UI", 9),
                             bg="white", fg="#1565c0", width=15, anchor="w").pack(side="left", padx=4)
                    tk.Label(r, text=row["customer_name"] or "Walk-in", font=("Segoe UI", 9),
                             bg="white", fg="#333", width=20, anchor="w").pack(side="left", padx=4)
                    tk.Label(r, text=f"Rs {row['total_amount']:,.0f}", font=("Segoe UI", 9, "bold"),
                             bg="white", fg="#2d5a1b", width=14, anchor="w").pack(side="left", padx=4)
                    tk.Label(r, text=row["sale_date"][:16], font=("Segoe UI", 9),
                             bg="white", fg="#666", width=20, anchor="w").pack(side="left", padx=4)
            else:
                tk.Label(self.recent_sales_frame, text="No sales recorded yet.",
                         font=("Segoe UI", 10), bg="white", fg="#999", pady=20).pack()
        finally:
            conn.close()
