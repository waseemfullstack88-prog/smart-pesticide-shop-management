import tkinter as tk
from tkinter import ttk, messagebox
import database
from datetime import datetime

class LeasesFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f0")
        self._build_ui()
        self.load_leases()

    def _build_ui(self):
        title_bar = tk.Frame(self, bg="#e65100", pady=10)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="Lease / Credit Management",
                 font=("Georgia", 15, "bold"), bg="#e65100", fg="white").pack(side="left", padx=20)

        bar = tk.Frame(self, bg="#ffe0b2", pady=8, padx=15)
        bar.pack(fill="x")

        tk.Label(bar, text="Search Customer:", font=("Segoe UI", 10, "bold"), bg="#ffe0b2").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self.load_leases())
        tk.Entry(bar, textvariable=self.search_var, font=("Segoe UI", 11),
                 width=25, relief="solid", bd=1).pack(side="left", padx=6)

        for text, cmd, color in [("View Ledger", self.view_ledger, "#1976d2"),
                                  ("Add Payment", self.add_payment, "#4caf50")]:
            tk.Button(bar, text=text, font=("Segoe UI", 9, "bold"), bg=color, fg="white",
                      relief="flat", cursor="hand2", command=cmd, padx=10, pady=4).pack(side="right", padx=3)

        tf = tk.Frame(self, bg="#f0f4f0")
        tf.pack(fill="both", expand=True, padx=15, pady=10)
        cols = ("Customer ID", "Name", "Phone", "Total Debt (Rs)", "Total Paid (Rs)", "Remaining Balance (Rs)")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
        for col, w in zip(cols, [80, 200, 150, 150, 150, 150]):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.view_ledger())

        self.summary_var = tk.StringVar()
        tk.Label(self, textvariable=self.summary_var, font=("Segoe UI", 11, "bold"),
                 bg="#ffe0b2", fg="#e65100", anchor="w", padx=15, pady=5).pack(fill="x")

    def load_leases(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        search = self.search_var.get().strip()
        conn = database.get_connection()
        try:
            query = """
            SELECT c.id, c.name, c.phone,
                   COALESCE((SELECT SUM(total_amount) FROM sales WHERE customer_id = c.id), 0) as total_debt,
                   COALESCE((SELECT SUM(paid_amount) FROM sales WHERE customer_id = c.id), 0) +
                   COALESCE((SELECT SUM(amount) FROM customer_payments WHERE customer_id = c.id), 0) as total_paid
            FROM customers c
            """
            params = []
            if search:
                query += " WHERE c.name LIKE ? OR c.phone LIKE ?"
                params += [f"%{search}%", f"%{search}%"]
            rows = conn.execute(query, params).fetchall()
        finally:
            conn.close()
        
        total_market_credit = 0
        for row in rows:
            balance = row["total_debt"] - row["total_paid"]
            if balance > 0:
                total_market_credit += balance
                self.tree.insert("", "end", values=(
                    row["id"], row["name"], row["phone"],
                    "{:,.0f}".format(row["total_debt"]),
                    "{:,.0f}".format(row["total_paid"]),
                    "{:,.0f}".format(balance)
                ))
                
        self.summary_var.set("Total Pending Balance in Market: Rs {:,.0f}".format(total_market_credit))

    def refresh(self):
        self.load_leases()

    def _get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a customer first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def _get_selected_name(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return self.tree.item(sel[0])["values"][1]

    def _get_selected_balance(self):
        sel = self.tree.selection()
        if not sel:
            return None
        bal_str = self.tree.item(sel[0])["values"][5]
        return float(str(bal_str).replace(",", ""))

    def add_payment(self):
        cid = self._get_selected_id()
        if cid:
            name = self._get_selected_name()
            balance = self._get_selected_balance()
            PaymentDialog(self, cid, name, balance, self.load_leases)

    def view_ledger(self):
        cid = self._get_selected_id()
        if cid:
            name = self._get_selected_name()
            balance = self._get_selected_balance()
            LedgerWindow(self, cid, name, balance)


class PaymentDialog(tk.Toplevel):
    def __init__(self, parent, customer_id, customer_name, balance, on_save):
        super().__init__(parent)
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.balance = balance
        self.on_save = on_save
        
        self.title("Add Payment")
        self.geometry("350x350")
        self.configure(bg="#f0f4f0")
        self.grab_set()
        
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry("350x350+{}+{}".format((sw-350)//2, (sh-350)//2))
        
        self._build()

    def _build(self):
        tk.Label(self, text="Receive Payment", font=("Georgia", 14, "bold"),
                 bg="#4caf50", fg="white", pady=10).pack(fill="x")
                 
        main = tk.Frame(self, bg="#f0f4f0", padx=30, pady=20)
        main.pack(fill="both", expand=True)
        
        tk.Label(main, text=f"Customer: {self.customer_name}", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").pack(anchor="w", pady=(0, 5))
        tk.Label(main, text=f"Remaining Balance: Rs {self.balance:,.0f}", font=("Segoe UI", 10), bg="#f0f4f0", fg="#d32f2f").pack(anchor="w", pady=(0, 15))
        
        tk.Label(main, text="Payment Amount (Rs):", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").pack(anchor="w")
        self.amt_var = tk.StringVar()
        tk.Entry(main, textvariable=self.amt_var, font=("Segoe UI", 11), relief="solid", bd=1).pack(fill="x", pady=2)
        
        tk.Label(main, text="Notes (Optional):", font=("Segoe UI", 10, "bold"), bg="#f0f4f0").pack(anchor="w", pady=(10, 0))
        self.notes_var = tk.StringVar()
        tk.Entry(main, textvariable=self.notes_var, font=("Segoe UI", 11), relief="solid", bd=1).pack(fill="x", pady=2)
        
        tk.Button(main, text="SAVE PAYMENT", font=("Segoe UI", 11, "bold"),
                  bg="#2d5a1b", fg="white", relief="flat", cursor="hand2",
                  command=self.save_payment, pady=8).pack(fill="x", pady=(20, 0))

    def save_payment(self):
        try:
            amt = float(self.amt_var.get())
            if amt <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Enter a valid positive amount.", parent=self)
            return
            
        if amt > self.balance:
            if not messagebox.askyesno("Warning", "Amount entered is greater than the remaining balance. Continue anyway?", parent=self):
                return
                
        conn = database.get_connection()
        try:
            conn.execute("INSERT INTO customer_payments (customer_id, amount, notes) VALUES (?, ?, ?)",
                         (self.customer_id, amt, self.notes_var.get().strip()))
            conn.commit()
        finally:
            conn.close()

        messagebox.showinfo("Success", "Payment recorded successfully.", parent=self)
        self.on_save()
        self.destroy()

class LedgerWindow(tk.Toplevel):
    def __init__(self, parent, customer_id, customer_name, balance):
        super().__init__(parent)
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.balance = balance
        
        self.title("Customer Ledger")
        self.geometry("700x500")
        self.configure(bg="#f0f4f0")
        
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry("700x500+{}+{}".format((sw-700)//2, (sh-500)//2))
        
        self._build()

    def _build(self):
        header = tk.Frame(self, bg="#1976d2", pady=15, padx=20)
        header.pack(fill="x")
        
        tk.Label(header, text=f"Ledger: {self.customer_name}", font=("Georgia", 16, "bold"), bg="#1976d2", fg="white").pack(side="left")
        tk.Label(header, text=f"Current Balance: Rs {self.balance:,.0f}", font=("Segoe UI", 12, "bold"), bg="#1976d2", fg="#ffeb3b").pack(side="right")
        
        tf = tk.Frame(self, bg="#f0f4f0")
        tf.pack(fill="both", expand=True, padx=20, pady=15)
        
        cols = ("Date", "Type", "Reference", "Credit (+)", "Debit (-)", "Balance")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=15)
        for col, w in zip(cols, [140, 100, 140, 100, 100, 100]):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)
            
        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        self._load_ledger()
        
    def _load_ledger(self):
        conn = database.get_connection()
        try:
            sales = conn.execute("SELECT sale_date as date, invoice_no, total_amount, paid_amount FROM sales WHERE customer_id = ?", (self.customer_id,)).fetchall()
            payments = conn.execute("SELECT payment_date as date, notes, amount FROM customer_payments WHERE customer_id = ?", (self.customer_id,)).fetchall()
        finally:
            conn.close()
        
        # Combine and sort by date
        transactions = []
        for s in sales:
            transactions.append({
                "date": s["date"],
                "type": "Sale",
                "ref": s["invoice_no"],
                "debit": s["total_amount"],
                "credit": s["paid_amount"]
            })
        for p in payments:
            transactions.append({
                "date": p["date"],
                "type": "Payment",
                "ref": p["notes"] or "Payment",
                "debit": 0,
                "credit": p["amount"]
            })
            
        transactions.sort(key=lambda x: x["date"])
        
        running_balance = 0
        for t in transactions:
            running_balance += t["debit"]
            running_balance -= t["credit"]
            
            self.tree.insert("", "end", values=(
                t["date"][:16],
                t["type"],
                t["ref"],
                "{:,.0f}".format(t["credit"]) if t["credit"] > 0 else "-",
                "{:,.0f}".format(t["debit"]) if t["debit"] > 0 else "-",
                "{:,.0f}".format(running_balance)
            ))
