import tkinter as tk
from tkinter import messagebox
import database
from login import LoginWindow
from dashboard import DashboardFrame
from products import ProductsFrame
from suppliers import SuppliersFrame
from customers import CustomersFrame
from sales import SalesFrame
from reports import ReportsFrame
from leases import LeasesFrame
from settings import SettingsFrame

class MainApp:
    def __init__(self, root, user):
        self.root = root
        self.user = user
        self.root.title("Smart Pesticide Shop — Management System")
        self.root.geometry("1000x650")
        self.root.minsize(900, 600)
        self.root.configure(bg="#f0f4f0")
        
        # Center the window
        self._center_window(1000, 650)
        
        # Setup Layout
        self.sidebar = tk.Frame(self.root, bg="#2d5a1b", width=200)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        
        self.content_area = tk.Frame(self.root, bg="#f0f4f0")
        self.content_area.pack(side="right", fill="both", expand=True)
        
        # User Info
        tk.Label(self.sidebar, text="🌿", font=("Segoe UI Emoji", 30), bg="#2d5a1b", fg="white").pack(pady=(20, 0))
        tk.Label(self.sidebar, text="Smart Pesticide Shop", font=("Georgia", 11, "bold"), bg="#2d5a1b", fg="#a8e063", wraplength=180, justify="center").pack(pady=(5, 20))
        tk.Label(self.sidebar, text=f"User: {self.user['username']}", font=("Segoe UI", 10), bg="#2d5a1b", fg="white").pack(pady=(0, 20))
        
        # Menu Buttons
        self.frames = {}
        self.current_frame = None
        
        menus = [
            ("Dashboard", DashboardFrame),
            ("Products", ProductsFrame),
            ("Sales", SalesFrame),
            ("Leases", LeasesFrame),
            ("Customers", CustomersFrame),
            ("Suppliers", SuppliersFrame),
            ("Reports", ReportsFrame),
            ("Settings", SettingsFrame),
        ]
        
        for text, frame_class in menus:
            btn = tk.Button(self.sidebar, text=text, font=("Segoe UI", 11, "bold"), 
                            bg="#388e3c", fg="white", activebackground="#4caf50", 
                            activeforeground="white", relief="flat", cursor="hand2", 
                            command=lambda tc=frame_class: self.show_frame(tc))
            btn.pack(fill="x", padx=10, pady=5)
            
            # Initialize frames
            if frame_class == SettingsFrame:
                frame_instance = frame_class(self.content_area, self.user)
            else:
                frame_instance = frame_class(self.content_area)
            self.frames[frame_class] = frame_instance
            
        logout_btn = tk.Button(self.sidebar, text="Logout", font=("Segoe UI", 11, "bold"), 
                               bg="#c62828", fg="white", activebackground="#e53935", 
                               activeforeground="white", relief="flat", cursor="hand2", 
                               command=self.logout)
        logout_btn.pack(side="bottom", fill="x", padx=10, pady=20)
        
        self.show_frame(DashboardFrame)

    def _center_window(self, w, h):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def show_frame(self, frame_class):
        if self.current_frame:
            self.current_frame.pack_forget()
        
        self.current_frame = self.frames[frame_class]
        self.current_frame.pack(fill="both", expand=True)
        
        # Call refresh if the frame has it
        if hasattr(self.current_frame, "refresh"):
            self.current_frame.refresh()

    def logout(self):
        self.root.destroy()
        start_app()

def start_app():
    # Ensure database is initialized
    database.initialize_database()

    root = tk.Tk()
    root.withdraw() # Hide root window initially

    def on_login_success(user):
        login_window.root.destroy()
        root.deiconify() # Show main window
        app = MainApp(root, user)

    login_root = tk.Toplevel(root)
    login_root.protocol("WM_DELETE_WINDOW", root.destroy)
    login_window = LoginWindow(login_root, on_login_success)

    root.mainloop()

if __name__ == "__main__":
    start_app()
