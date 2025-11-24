# Joshua Cabalka
# CS 361
# Letaw, Mali
# 10/28/25
# This code contains the main program implementation for a garage management
# service. All function calls are handled within this code. GUI is created using 
# tkinter. There are additional features that are yet to be implemented.

import os
import datetime
import hashlib
import tkinter as tk
from tkinter import messagebox, ttk
import json
import requests

# Store the account info in the user authentication microservice
USER_PREFS = "user_prefs.json"
# Store the cars for each account here
CARS = "cars.txt"

# Microservice base urls:
AUTH_BASE = "http://127.0.0.1:5001"
CALC_URL = "http://127.0.0.1:5004/calculate"
DATETIME_BASE = "http://127.0.0.1:5003"
CONVERT_BASE = "http://127.0.0.1:5005"

# Color scheme
COLORS = {
    'primary': '#2c3e50',      # Dark blue-gray
    'secondary': '#34495e',    # Lighter blue-gray
    'accent': '#3498db',       # Bright blue
    'success': '#27ae60',      # Green
    'background': '#ecf0f1',   # Light gray
    'white': '#ffffff',
    'text': '#2c3e50',
    'text_light': '#7f8c8d',
    'border': '#bdc3c7',
    'hover': '#2980b9',
}

# Encrypt the user's data
def compute_sha(text_value: str) -> str:
    # Return a sha_256 hex for the provided password
    return hashlib.sha256(text_value.encode("utf-8")).hexdigest()

# Create storage files if not found
def create_storage() -> None:
    if not os.path.exists(USER_PREFS):
        with open(USER_PREFS, "w", encoding="utf-8") as f:
            json.dump({}, f)
    if not os.path.exists(CARS):
        open(CARS, "w", encoding="utf-8").close()

# User preference helper function for unit selection
def load_user_prefs():
    if not os.path.exists(USER_PREFS):
        return {}
    try:
        with open(USER_PREFS, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}
    
def save_user_prefs(prefs):
    with open(USER_PREFS, "w", encoding="utf-8") as f:
        json.dump(prefs, f, indent=2)

def get_units_for_user(login_name: str) -> str:
    prefs = load_user_prefs()
    user_settings = prefs.get(login_name,{})
    return user_settings.get("units", "imperial")

def set_units_for_user(login_name: str, units_value: str) -> None:
    prefs = load_user_prefs()
    user_settings = prefs.get(login_name, {})
    user_settings["units"] = units_value
    prefs[login_name] = user_settings
    save_user_prefs(prefs)

# Microservice client helper functions
# Call the user-auth microservice /register endpoint
def auth_register(login_name: str, password: str):
    try:
        response = requests.post(
            f"{AUTH_BASE}/register",
            json={"username": login_name, "password": password},
            timeout=3,
        )
    except requests.RequestException as exc:
        return False, f"Auth service unavailable: {exc}"
    try:
        data = response.json()
    except ValueError:
        return False, "Invalid response from auth service."
    if response.status_code >= 400 or not data.get("ok", False):
        return False, data.get("error", f"Registration failed ({response.status_code})")
    return True, data.get("message", "User registered successfully.")

# Call the user-auth microservice /login endpoint
def auth_login(login_name: str, password: str):
    try:
        response = requests.post(
            f"{AUTH_BASE}/login",
            json={"username": login_name, "password": password},
            timeout=3,
        )
    except requests.RequestException as exc:
        return False, None, None, f"Auth service unavailable: {exc}"
    try:
        data = response.json()
    except ValueError:
        return False, None, None, "Invalid response from auth service."
    if response.status_code == 200 and data.get("ok", False):
        return True, data.get("user", login_name), data.get("token"), None
    return False, None, None, data.get("error", f"Login failed ({response.status_code})")

# Call calculator microservice and return (result, error)
def call_calculator(operation, a, b):
    try:
        response = requests.post(
            CALC_URL,
            json={"operation": operation, "a": a, "b": b},
            timeout=3,
        )
    except requests.RequestException as exc:
        return None, f"Calculator service unavailable: {exc}"
    try:
        data = response.json()
    except ValueError:
        return None, "Invalid response from calculator service."
    if response.status_code >= 400 or not data.get("ok", False):
        return None, data.get("error", f"Calculation failed ({response.status_code})")
    return data.get("result"), None

# Call unit-converter microservice distance endpoint and return (converted_value, error)
def convert_distance(value, from_unit: str, to_unit: str):
    try:
        response = requests.get(
            f"{CONVERT_BASE}/convert/distance",
            params={"value": str(value), "from": from_unit, "to": to_unit},
            timeout=3,
        )
    except requests.RequestException as exc:
        return None, f"Converter service unavailable: {exc}"
    try:
        data = response.json()
    except ValueError:
        return None, "Invalid response from converter service."
    if response.status_code >= 400 or not data.get("ok", False):
        return None, data.get("error", f"Conversion failed ({response.status_code})")
    return data.get("converted_value"), None

def fetch_remote_date():
    try:
        response = requests.get(f"{DATETIME_BASE}/date", timeout=2)
        data = response.json()
        return data.get("date")
    except Exception:
        return None
    
def fetch_remote_time():
    try:
        response = requests.get(f"{DATETIME_BASE}/time", timeout=2)
        data = response.json()
        return data.get("time")
    except Exception:
        return None

# Add a new car to the owners record
def add_car(plain_email: str, make: str, model: str, year: str, mileage: str, notes: str, last_oil_mileage: str = "") -> None:
    owner_email = compute_sha(plain_email)
    car_line = ",".join(
        [
            owner_email,
            make,
            model,
            str(year),
            str(mileage),
            notes,
            str(last_oil_mileage),
        ]
    )
    with open(CARS, "a", encoding="utf-8") as file_handle:
        file_handle.write(car_line + "\n")

# Return a list of cars for the given email
def get_car(plain_email: str):
    owner_email = compute_sha(plain_email)
    owned_cars = []
    if not os.path.exists(CARS):
        return owned_cars
    with open(CARS, "r", encoding="utf-8") as file_handle:
        for line in file_handle:
            line_stripped = line.rstrip("\n")
            line_fields = line_stripped.split(",", 6)
            if len(line_fields) >= 6:
                line_owner = line_fields[0]
                if line_owner == owner_email:
                    car_record = {
                        "make": line_fields[1],
                        "model": line_fields[2],
                        "year": line_fields[3],
                        "mileage": line_fields[4],
                        "notes": line_fields[5],
                        "last_oil_mileage": line_fields[6] if len(line_fields) >= 7 else "",
                    }
                    owned_cars.append(car_record)
    return owned_cars

# Rewrite the cars.txt file with the given user's data, keeping other users' lines. 
def write_cars(plain_email: str, user_cars) -> None:
    owner_email = compute_sha(plain_email)
    preserve_lines = []
    if os.path.exists(CARS):
        with open(CARS, "r", encoding="utf-8") as file_handle:
            for line in file_handle:
                line_stripped = line.rstrip("\n")
                line_fields = line_stripped.split(",", 6)
                if len(line_fields) >= 6 and line_fields[0] == owner_email:
                    continue
                preserve_lines.append(line_stripped)
    for car in user_cars:
        new_line = ",".join(
            [
                owner_email,
                car.get("make", ""),
                car.get("model", ""),
                str(car.get("year", "")),
                str(car.get("mileage", "")),
                car.get("notes", ""),
                str(car.get("last_oil_mileage", "")),
            ]
        )
        preserve_lines.append(new_line)
    with open(CARS, "w", encoding="utf-8") as file_handle:
        for out_line in preserve_lines:
            file_handle.write(out_line + "\n")

# GUI setup for mygarage
class GarageUI:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MyGarage")
        self.root.configure(bg=COLORS['background'])
        self.session_email = None
        self.session_username = ""
        self.session_token = None
        self.unit_preference = "imperial"
        self.datetime_label = None

        # Configure ttk styles
        self.setup_styles()
        
        create_storage()
        self.welcome_screen()
        # Start periodic datetime updates
        self.root.after(1000, self.refresh_datetime)

    # Configure ttk widget styles for consistent appearance
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Button style
        style.configure('Primary.TButton',
                       background=COLORS['accent'],
                       foreground=COLORS['white'],
                       borderwidth=0,
                       focuscolor='none',
                       padding=(20, 10))
        style.map('Primary.TButton',
                 background=[('active', COLORS['hover'])])
        
        style.configure('Secondary.TButton',
                       background=COLORS['secondary'],
                       foreground=COLORS['white'],
                       borderwidth=0,
                       focuscolor='none',
                       padding=(15, 8))
        style.map('Secondary.TButton',
                 background=[('active', COLORS['primary'])])

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # Create a consistent header for all screens
    def create_header(self, title, show_back=False, back_command=None):
        header_frame = tk.Frame(self.root, bg=COLORS['primary'], height=70)
        header_frame.pack(fill='x', side='top')
        header_frame.pack_propagate(False)
        
        # Title
        tk.Label(
            header_frame,
            text=title,
            font=('Segoe UI', 20, 'bold'),
            bg=COLORS['primary'],
            fg=COLORS['white']
        ).pack(side='left', padx=25, pady=20)
        
        # Back button if needed
        if show_back and back_command:
            tk.Button(
                header_frame,
                text="← Back",
                font=('Segoe UI', 10),
                bg=COLORS['secondary'],
                fg=COLORS['white'],
                bd=0,
                padx=15,
                pady=8,
                cursor='hand2',
                command=back_command
            ).pack(side='right', padx=20)

    # Create a card-style frame for content
    def create_card_frame(self, parent, title=None):
        card = tk.Frame(parent, bg=COLORS['white'], relief='flat', bd=0)
        card.pack(fill='both', expand=True, padx=30, pady=20)
        
        if title:
            tk.Label(
                card,
                text=title,
                font=('Segoe UI', 14, 'bold'),
                bg=COLORS['white'],
                fg=COLORS['text']
            ).pack(anchor='w', padx=20, pady=(20, 10))
        
        return card

    # Create a labeled input field
    def create_input_field(self, parent, label_text, show='', width=40):
        field_frame = tk.Frame(parent, bg=COLORS['white'])
        field_frame.pack(fill='x', padx=20, pady=8)
        
        tk.Label(
            field_frame,
            text=label_text,
            font=('Segoe UI', 10),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(anchor='w', pady=(0, 4))
        
        entry = tk.Entry(
            field_frame,
            font=('Segoe UI', 11),
            bd=1,
            relief='solid',
            width=width,
            show=show
        )
        entry.pack(fill='x', ipady=6)
        
        return entry

    # Create a styled button
    def create_button(self, parent, text, command, style='primary'):
        bg_color = COLORS['accent'] if style == 'primary' else COLORS['secondary']
        hover_color = COLORS['hover'] if style == 'primary' else COLORS['primary']
        
        btn = tk.Button(
            parent,
            text=text,
            font=('Segoe UI', 11),
            bg=bg_color,
            fg=COLORS['white'],
            bd=0,
            padx=25,
            pady=10,
            cursor='hand2',
            command=command
        )
        
        # Hover effect
        btn.bind('<Enter>', lambda e: btn.config(bg=hover_color))
        btn.bind('<Leave>', lambda e: btn.config(bg=bg_color))
        
        return btn

    def build_status_bar(self):
        status_frame = tk.Frame(self.root, bg=COLORS['secondary'], height=30)
        status_frame.pack(side="bottom", fill="x")
        status_frame.pack_propagate(False)
        
        self.datetime_label = tk.Label(
            status_frame,
            text="Date/Time: --",
            font=('Segoe UI', 9),
            bg=COLORS['secondary'],
            fg=COLORS['white']
        )
        self.datetime_label.pack(side="left", padx=15, pady=5)

    def refresh_datetime(self):
        if self.datetime_label is not None:
            date_text = fetch_remote_date()
            time_text = fetch_remote_time()
            if date_text and time_text:
                self.datetime_label.config(text=f"{date_text} {time_text}")
            else:
                now = datetime.datetime.now()
                self.datetime_label.config(text=now.strftime("%Y-%m-%d %H:%M:%S"))
        self.root.after(60000, self.refresh_datetime)

    def welcome_screen(self):
        self.clear_window()
        
        # Header
        self.create_header("MyGarage")
        
        # Main scrollable container
        main_container = tk.Frame(self.root, bg=COLORS['background'])
        main_container.pack(fill='both', expand=True)
        
        # Login card - centered
        card_wrapper = tk.Frame(main_container, bg=COLORS['background'])
        card_wrapper.pack(expand=True, pady=40)
        
        card = tk.Frame(card_wrapper, bg=COLORS['white'], relief='flat', bd=0)
        card.pack(padx=50)
        
        # Welcome message
        tk.Label(
            card,
            text="Welcome Back",
            font=('Segoe UI', 18, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(pady=(30, 5))
        
        tk.Label(
            card,
            text="Sign in to manage your vehicles",
            font=('Segoe UI', 10),
            bg=COLORS['white'],
            fg=COLORS['text_light']
        ).pack(pady=(0, 20))
        
        # Input fields
        self.input_email = self.create_input_field(card, "Email Address")
        self.input_password = self.create_input_field(card, "Password", show="*")
        
        # Buttons
        button_frame = tk.Frame(card, bg=COLORS['white'])
        button_frame.pack(pady=20, padx=20, fill='x')
        
        self.create_button(button_frame, "Login", self.login, 'primary').pack(fill='x', pady=5)
        self.create_button(button_frame, "Create Account", self.registration_screen, 'secondary').pack(fill='x', pady=5)
        
        # Help link
        help_btn = tk.Label(
            card,
            text="Need help?",
            font=('Segoe UI', 9, 'underline'),
            bg=COLORS['white'],
            fg=COLORS['accent'],
            cursor='hand2'
        )
        help_btn.pack(pady=(0, 30))
        help_btn.bind('<Button-1>', lambda e: self.help_screen())
        
        # Info section at bottom
        info_frame = tk.Frame(main_container, bg=COLORS['white'], relief='flat')
        info_frame.pack(side='bottom', fill='x', padx=30, pady=(0, 10))
        
        tk.Label(
            info_frame,
            text="Organize Your Vehicles",
            font=('Segoe UI', 12, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(anchor='w', padx=20, pady=(15, 5))
        
        tk.Label(
            info_frame,
            text="Track vehicle details, maintenance records, and mileage all in one secure place.",
            font=('Segoe UI', 10),
            bg=COLORS['white'],
            fg=COLORS['text_light'],
            wraplength=900,
            justify='left'
        ).pack(anchor='w', padx=20, pady=(0, 15))

        self.build_status_bar()

    def registration_screen(self):
        self.clear_window()
        
        container = tk.Frame(self.root, bg=COLORS['background'])
        container.pack(fill='both', expand=True)
        
        self.create_header("Create Account", show_back=True, back_command=self.welcome_screen)
        
        # Center content
        center_frame = tk.Frame(container, bg=COLORS['background'])
        center_frame.pack(expand=True)
        
        card = tk.Frame(center_frame, bg=COLORS['white'], relief='flat', width=450)
        card.pack(pady=20)
        card.pack_propagate(False)
        
        tk.Label(
            card,
            text="Join MyGarage",
            font=('Segoe UI', 18, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(pady=(30, 5))
        
        tk.Label(
            card,
            text="Start managing your vehicles today",
            font=('Segoe UI', 10),
            bg=COLORS['white'],
            fg=COLORS['text_light']
        ).pack(pady=(0, 20))
        
        self.reg_email = self.create_input_field(card, "Email Address")
        self.reg_password = self.create_input_field(card, "Password", show="*")
        self.reg_confirm = self.create_input_field(card, "Confirm Password", show="*")
        
        button_frame = tk.Frame(card, bg=COLORS['white'])
        button_frame.pack(pady=20, padx=20, fill='x')
        
        self.create_button(button_frame, "Create Account", self.create_account, 'primary').pack(fill='x', pady=(0, 30))

        self.build_status_bar()

    def garage_screen(self):
        self.clear_window()
        
        container = tk.Frame(self.root, bg=COLORS['background'])
        container.pack(fill='both', expand=True)
        
        # Top navigation bar
        nav_frame = tk.Frame(self.root, bg=COLORS['primary'], height=70)
        nav_frame.pack(fill='x', side='top')
        nav_frame.pack_propagate(False)
        
        display_name = self.session_username or self.session_email
        tk.Label(
            nav_frame,
            text=f"My Garage",
            font=('Segoe UI', 20, 'bold'),
            bg=COLORS['primary'],
            fg=COLORS['white']
        ).pack(side='left', padx=25, pady=20)
        
        # Nav buttons
        nav_buttons = tk.Frame(nav_frame, bg=COLORS['primary'])
        nav_buttons.pack(side='right', padx=20)
        
        for text, cmd in [("Account", self.account_info_screen), ("Help", self.help_screen), ("Logout", self.logout)]:
            btn = tk.Button(
                nav_buttons,
                text=text,
                font=('Segoe UI', 10),
                bg=COLORS['secondary'],
                fg=COLORS['white'],
                bd=0,
                padx=15,
                pady=8,
                cursor='hand2',
                command=cmd
            )
            btn.pack(side='left', padx=5)
        
        # Main content
        content_frame = tk.Frame(container, bg=COLORS['background'])
        content_frame.pack(fill='both', expand=True, padx=30, pady=20)
        
        # Cars list card
        list_card = tk.Frame(content_frame, bg=COLORS['white'], relief='flat')
        list_card.pack(fill='both', expand=True)
        
        # Card header
        header = tk.Frame(list_card, bg=COLORS['white'])
        header.pack(fill='x', padx=20, pady=(20, 10))
        
        tk.Label(
            header,
            text="Your Vehicles",
            font=('Segoe UI', 16, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(side='left')
        
        self.create_button(header, "+ Add Vehicle", self.add_car_screen, 'primary').pack(side='right')
        
        # Cars listbox with scrollbar
        list_frame = tk.Frame(list_card, bg=COLORS['white'])
        list_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side='right', fill='y')
        
        self.cars_listbox = tk.Listbox(
            list_frame,
            font=('Segoe UI', 11),
            bd=1,
            relief='solid',
            selectmode='single',
            yscrollcommand=scrollbar.set,
            highlightthickness=0
        )
        self.cars_listbox.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.cars_listbox.yview)
        
        user_cars = get_car(self.session_email)
        for car_record in user_cars:
            mileage_display = self.format_mileage_for_display(car_record.get("mileage", ""))
            row_text = f"{car_record['make']} {car_record['model']} | {car_record['year']} | {mileage_display}"
            self.cars_listbox.insert(tk.END, row_text)
        
        # Bottom section
        bottom_frame = tk.Frame(list_card, bg=COLORS['white'])
        bottom_frame.pack(fill='x', padx=20, pady=20)
        
        total_cars = len(user_cars)
        calc_result, calc_err = call_calculator("add", total_cars, 0)
        if calc_result is not None:
            total_text = f"Total vehicles: {int(calc_result)}"
        else:
            total_text = f"Total vehicles: {total_cars}"
        
        tk.Label(
            bottom_frame,
            text=total_text,
            font=('Segoe UI', 11),
            bg=COLORS['white'],
            fg=COLORS['text_light']
        ).pack(side='left')
        
        button_group = tk.Frame(bottom_frame, bg=COLORS['white'])
        button_group.pack(side='right')
        
        self.create_button(button_group, "View Details", self.selected_car_screen, 'secondary').pack(side='left', padx=5)
        self.create_button(button_group, "Tools", self.tools_screen, 'secondary').pack(side='left', padx=5)

        self.build_status_bar()
    
    def format_mileage_for_display(self, mileage_text: str) -> str:
        if not mileage_text:
            return "N/A"
        try:
            value = float(mileage_text)
        except ValueError:
            return mileage_text
        if self.unit_preference == "imperial":
            return f"{value:,.0f} miles"
        converted, err = convert_distance(value, "miles", "kilometers")
        if converted is None:
            return f"{value:,.0f} miles"
        return f"{converted:,.0f} km"

    def add_car_screen(self):
        self.clear_window()
        
        container = tk.Frame(self.root, bg=COLORS['background'])
        container.pack(fill='both', expand=True)
        
        self.create_header("Add Vehicle", show_back=True, back_command=self.garage_screen)
        
        card = self.create_card_frame(container)
        
        form_frame = tk.Frame(card, bg=COLORS['white'])
        form_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Two column layout
        left_col = tk.Frame(form_frame, bg=COLORS['white'])
        left_col.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        right_col = tk.Frame(form_frame, bg=COLORS['white'])
        right_col.pack(side='left', fill='both', expand=True, padx=(10, 0))
        
        self.field_make = self.create_input_field(left_col, "Make *")
        self.field_model = self.create_input_field(left_col, "Model *")
        self.field_year = self.create_input_field(left_col, "Year *", width=20)
        
        self.field_mileage = self.create_input_field(right_col, "Current Mileage (miles) *")
        self.field_last_oil = self.create_input_field(right_col, "Last Oil Change Mileage")
        self.field_notes = self.create_input_field(right_col, "Service Notes")
        
        button_frame = tk.Frame(card, bg=COLORS['white'])
        button_frame.pack(pady=(0, 20), padx=20)
        
        self.create_button(button_frame, "Save Vehicle", self.save_new_car, 'primary').pack(side='left', padx=5)

        self.build_status_bar()

    def selected_car_screen(self):
        selection_index = self.cars_listbox.curselection()
        if not selection_index:
            messagebox.showerror("Error", "Please select a vehicle first")
            return
        self.selected_car_index = selection_index[0]
        user_cars = get_car(self.session_email)
        selected_car_dict = user_cars[self.selected_car_index]
        self.edit_car_screen(selected_car_dict)

    def edit_car_screen(self, car_dict: dict):
        self.clear_window()
        
        container = tk.Frame(self.root, bg=COLORS['background'])
        container.pack(fill='both', expand=True)
        
        self.create_header("Vehicle Details", show_back=True, back_command=self.garage_screen)
        
        card = self.create_card_frame(container)
        
        form_frame = tk.Frame(card, bg=COLORS['white'])
        form_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        left_col = tk.Frame(form_frame, bg=COLORS['white'])
        left_col.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        right_col = tk.Frame(form_frame, bg=COLORS['white'])
        right_col.pack(side='left', fill='both', expand=True, padx=(10, 0))
        
        self.field_make = self.create_input_field(left_col, "Make")
        self.field_make.insert(0, car_dict.get("make", ""))
        
        self.field_model = self.create_input_field(left_col, "Model")
        self.field_model.insert(0, car_dict.get("model", ""))
        
        self.field_year = self.create_input_field(left_col, "Year", width=20)
        self.field_year.insert(0, car_dict.get("year", ""))
        
        self.field_mileage = self.create_input_field(right_col, "Current Mileage (miles)")
        self.field_mileage.insert(0, car_dict.get("mileage", ""))
        
        self.field_last_oil = self.create_input_field(right_col, "Last Oil Change Mileage")
        self.field_last_oil.insert(0, car_dict.get("last_oil_mileage", ""))
        
        self.field_notes = self.create_input_field(right_col, "Service Notes")
        self.field_notes.insert(0, car_dict.get("notes", ""))
        
        # Next oil change info
        info_frame = tk.Frame(card, bg=COLORS['background'], relief='flat', bd=1)
        info_frame.pack(fill='x', padx=20, pady=10)
        
        self.next_oil_label = tk.Label(
            info_frame,
            text="",
            font=('Segoe UI', 10),
            bg=COLORS['background'],
            fg=COLORS['text']
        )
        self.next_oil_label.pack(padx=15, pady=10)
        
        self.update_next_oil_label()
        self.field_last_oil.bind("<FocusOut>", lambda e: self.update_next_oil_label())
        
        button_frame = tk.Frame(card, bg=COLORS['white'])
        button_frame.pack(pady=(0, 20), padx=20)
        
        self.create_button(button_frame, "Save Changes", self.save_car_changes, 'primary').pack(side='left', padx=5)

        self.build_status_bar()

    def update_next_oil_label(self):
        if not hasattr(self, "field_last_oil") or not hasattr(self, "next_oil_label"):
            return
        value_text = self.field_last_oil.get().strip()
        if not value_text:
            self.next_oil_label.config(text="ℹ Next oil change: Enter last oil change mileage")
            return
        try:
            last_value = float(value_text)
        except ValueError:
            self.next_oil_label.config(text="⚠ Invalid mileage value")
            return
        result, err = call_calculator("add", last_value, 6000)
        if result is None:
            self.next_oil_label.config(text="⚠ Calculator service unavailable")
            return
        next_value = result
        display_value = next_value
        unit_label = "miles"
        if self.unit_preference == "scientific":
            converted, cerr = convert_distance(next_value, "miles", "kilometers")
            if converted is not None:
                display_value = converted
                unit_label = "km"
        try:
            display_value = round(float(display_value), 2)
        except Exception:
            pass
        self.next_oil_label.config(text=f"🔧 Next oil change recommended around: {display_value:,.0f} {unit_label}")
        
    def account_info_screen(self):
        self.clear_window()
        
        container = tk.Frame(self.root, bg=COLORS['background'])
        container.pack(fill='both', expand=True)
        
        self.create_header("Account Settings", show_back=True, back_command=self.garage_screen)
        
        card = self.create_card_frame(container)
        
        # Account info section
        info_section = tk.Frame(card, bg=COLORS['white'])
        info_section.pack(fill='x', padx=20, pady=20)
        
        tk.Label(
            info_section,
            text="Profile Information",
            font=('Segoe UI', 12, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(anchor='w', pady=(0, 10))
        
        display_name = self.session_username or self.session_email
        
        for label, value in [("Name", display_name), ("Email", self.session_email)]:
            row = tk.Frame(info_section, bg=COLORS['white'])
            row.pack(fill='x', pady=5)
            tk.Label(
                row,
                text=f"{label}:",
                font=('Segoe UI', 10, 'bold'),
                bg=COLORS['white'],
                fg=COLORS['text']
            ).pack(side='left')
            tk.Label(
                row,
                text=value,
                font=('Segoe UI', 10),
                bg=COLORS['white'],
                fg=COLORS['text_light']
            ).pack(side='left', padx=10)
        
        # Preferences section
        tk.Frame(card, bg=COLORS['border'], height=1).pack(fill='x', padx=20, pady=20)
        
        prefs_section = tk.Frame(card, bg=COLORS['white'])
        prefs_section.pack(fill='x', padx=20, pady=(0, 20))
        
        tk.Label(
            prefs_section,
            text="Unit Preferences",
            font=('Segoe UI', 12, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(anchor='w', pady=(0, 10))
        
        self.unit_var = tk.StringVar(value=self.unit_preference)
        
        for value, text in [("imperial", "Imperial (miles, feet, pounds)"), 
                           ("scientific", "Metric (km, meters, kg)")]:
            tk.Radiobutton(
                prefs_section,
                text=text,
                variable=self.unit_var,
                value=value,
                font=('Segoe UI', 10),
                bg=COLORS['white'],
                fg=COLORS['text'],
                selectcolor=COLORS['white'],
                activebackground=COLORS['white']
            ).pack(anchor='w', pady=2)
        
        button_frame = tk.Frame(card, bg=COLORS['white'])
        button_frame.pack(pady=(20, 20), padx=20)
        
        self.create_button(button_frame, "Save Settings", self.save_account, 'primary').pack()

        self.build_status_bar()

    def help_screen(self):
        self.clear_window()
        
        container = tk.Frame(self.root, bg=COLORS['background'])
        container.pack(fill='both', expand=True)
        
        back_cmd = self.garage_screen if self.session_email else self.welcome_screen
        self.create_header("Help & Support", show_back=True, back_command=back_cmd)
        
        card = self.create_card_frame(container)
        
        help_items = [
            ("📝 Adding a Vehicle", "Go to your garage and click '+ Add Vehicle'. Fill in the required fields and click save."),
            ("✏️ Updating Information", "Select a vehicle from your list and click 'View Details' to edit any information."),
            ("⚙️ Changing Units", "Visit 'Account Settings' to switch between Imperial and Metric units."),
            ("🔧 Using Tools", "Access the calculator and unit converter from the Tools menu in your garage."),
            ("📧 Support", "Need help? Contact us at support@garagemanager.com"),
        ]
        
        for title, desc in help_items:
            item_frame = tk.Frame(card, bg=COLORS['white'])
            item_frame.pack(fill='x', padx=20, pady=10)
            
            tk.Label(
                item_frame,
                text=title,
                font=('Segoe UI', 11, 'bold'),
                bg=COLORS['white'],
                fg=COLORS['text']
            ).pack(anchor='w')
            
            tk.Label(
                item_frame,
                text=desc,
                font=('Segoe UI', 10),
                bg=COLORS['white'],
                fg=COLORS['text_light'],
                wraplength=800,
                justify='left'
            ).pack(anchor='w', pady=(2, 0))

        self.build_status_bar()

    def tools_screen(self):
        self.clear_window()
        
        container = tk.Frame(self.root, bg=COLORS['background'])
        container.pack(fill='both', expand=True)
        
        self.create_header("Tools", show_back=True, back_command=self.garage_screen)
        
        # Calculator card
        calc_card = tk.Frame(container, bg=COLORS['white'], relief='flat')
        calc_card.pack(fill='x', padx=30, pady=(20, 10))
        
        tk.Label(
            calc_card,
            text="🔢 Calculator",
            font=('Segoe UI', 14, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(anchor='w', padx=20, pady=(20, 10))
        
        calc_form = tk.Frame(calc_card, bg=COLORS['white'])
        calc_form.pack(fill='x', padx=20, pady=10)
        
        self.calc_a_entry = tk.Entry(calc_form, font=('Segoe UI', 11), width=12, bd=1, relief='solid')
        self.calc_a_entry.pack(side='left', padx=5, ipady=5)
        
        self.calc_op_var = tk.StringVar(value="add")
        operations = {"add": "+", "subtract": "−", "multiply": "×", "divide": "÷"}
        op_menu = tk.OptionMenu(calc_form, self.calc_op_var, *operations.keys())
        op_menu.config(font=('Segoe UI', 11), bd=1, relief='solid')
        op_menu.pack(side='left', padx=5)
        
        self.calc_b_entry = tk.Entry(calc_form, font=('Segoe UI', 11), width=12, bd=1, relief='solid')
        self.calc_b_entry.pack(side='left', padx=5, ipady=5)
        
        self.create_button(calc_form, "Calculate", self.run_calculator_tool, 'primary').pack(side='left', padx=10)
        
        self.calc_result_label = tk.Label(
            calc_card,
            text="Result: ",
            font=('Segoe UI', 11),
            bg=COLORS['white'],
            fg=COLORS['text']
        )
        self.calc_result_label.pack(anchor='w', padx=20, pady=(5, 20))
        
        # Converter card
        conv_card = tk.Frame(container, bg=COLORS['white'], relief='flat')
        conv_card.pack(fill='x', padx=30, pady=10)
        
        tk.Label(
            conv_card,
            text="📏 Distance Converter",
            font=('Segoe UI', 14, 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text']
        ).pack(anchor='w', padx=20, pady=(20, 10))
        
        conv_form = tk.Frame(conv_card, bg=COLORS['white'])
        conv_form.pack(fill='x', padx=20, pady=10)
        
        self.conv_value_entry = tk.Entry(conv_form, font=('Segoe UI', 11), width=12, bd=1, relief='solid')
        self.conv_value_entry.pack(side='left', padx=5, ipady=5)
        
        self.conv_from_var = tk.StringVar(value="miles")
        from_menu = tk.OptionMenu(conv_form, self.conv_from_var, "miles", "kilometers", "meters", "feet")
        from_menu.config(font=('Segoe UI', 11), bd=1, relief='solid')
        from_menu.pack(side='left', padx=5)
        
        tk.Label(conv_form, text="to", font=('Segoe UI', 11), bg=COLORS['white']).pack(side='left', padx=5)
        
        self.conv_to_var = tk.StringVar(value="kilometers")
        to_menu = tk.OptionMenu(conv_form, self.conv_to_var, "miles", "kilometers", "meters", "feet")
        to_menu.config(font=('Segoe UI', 11), bd=1, relief='solid')
        to_menu.pack(side='left', padx=5)
        
        self.create_button(conv_form, "Convert", self.run_converter_tool, 'primary').pack(side='left', padx=10)
        
        self.conv_result_label = tk.Label(
            conv_card,
            text="Result: ",
            font=('Segoe UI', 11),
            bg=COLORS['white'],
            fg=COLORS['text']
        )
        self.conv_result_label.pack(anchor='w', padx=20, pady=(5, 20))

        self.build_status_bar()

    def run_calculator_tool(self):
        a_text = self.calc_a_entry.get().strip()
        b_text = self.calc_b_entry.get().strip()
        op = self.calc_op_var.get()
        try:
            a_val = float(a_text)
            b_val = float(b_text)
        except ValueError:
            self.calc_result_label.config(text="Result: Please enter valid numbers")
            return
        result, err = call_calculator(op, a_val, b_val)
        if result is None:
            self.calc_result_label.config(text=f"Result: Error - {err}")
        else:
            self.calc_result_label.config(text=f"Result: {result}")

    def run_converter_tool(self):
        value_text = self.conv_value_entry.get().strip()
        try:
            value = float(value_text)
        except ValueError:
            self.conv_result_label.config(text="Result: Please enter a valid number")
            return
        from_unit = self.conv_from_var.get()
        to_unit = self.conv_to_var.get()
        converted, err = convert_distance(value, from_unit, to_unit)
        if converted is None:
            self.conv_result_label.config(text=f"Result: Error - {err}")
        else:
            self.conv_result_label.config(text=f"Result: {converted:.2f} {to_unit}")

    def login(self):
        entered_email = self.input_email.get().strip()
        entered_password = self.input_password.get().strip()
        if not entered_email or not entered_password:
            messagebox.showerror("Error", "Email and password are required")
            return
        ok, user_name, token, error_msg = auth_login(entered_email, entered_password)
        if not ok:
            messagebox.showerror("Login Failed", error_msg or "Invalid email or password")
            return
        self.session_email = entered_email
        self.session_username = user_name or entered_email
        self.session_token = token
        self.unit_preference = get_units_for_user(self.session_email)
        self.garage_screen()

    def create_account(self):
        new_email = self.reg_email.get().strip()
        new_password = self.reg_password.get().strip()
        new_password_confirmation = self.reg_confirm.get().strip()

        if not new_email or not new_password or not new_password_confirmation:
            messagebox.showerror("Error", "All fields are required")
            return
        if new_password != new_password_confirmation:
            messagebox.showerror("Error", "Passwords do not match")
            return

        ok, msg = auth_register(new_email, new_password)
        if not ok:
            messagebox.showerror("Registration Failed", msg)
            return

        ok_login, user_name, token, error_msg = auth_login(new_email, new_password)
        if not ok_login:
            messagebox.showerror("Error", error_msg or "Account created but login failed")
            return

        self.session_email = new_email
        self.session_username = user_name or new_email
        self.session_token = token
        self.unit_preference = get_units_for_user(self.session_email)
        messagebox.showinfo("Success", "Account created successfully!")
        self.garage_screen()

    def logout(self):
        confirm = messagebox.askyesno("Logout", "Are you sure you want to logout?")
        if confirm:
            self.session_email = None
            self.session_username = ""
            self.session_token = None
            self.unit_preference = "imperial"
            self.welcome_screen()

    def save_new_car(self):
        car_make_value = self.field_make.get().strip()
        car_model_value = self.field_model.get().strip()
        car_year_value = self.field_year.get().strip()
        car_mileage_value = self.field_mileage.get().strip()
        car_notes_value = self.field_notes.get().strip()
        last_oil_value = self.field_last_oil.get().strip()

        if not car_make_value or not car_model_value or not car_year_value or not car_mileage_value:
            messagebox.showerror("Error", "Make, model, year, and mileage are required")
            return
        add_car(
            self.session_email,
            car_make_value,
            car_model_value,
            car_year_value,
            car_mileage_value,
            car_notes_value,
            last_oil_value,
        )
        messagebox.showinfo("Success", "Vehicle added successfully!")
        self.garage_screen()

    def save_car_changes(self):
        user_cars = get_car(self.session_email)
        if 0 <= getattr(self, "selected_car_index", -1) < len(user_cars):
            user_cars[self.selected_car_index] = {
                "make": self.field_make.get().strip(),
                "model": self.field_model.get().strip(),
                "year": self.field_year.get().strip(),
                "mileage": self.field_mileage.get().strip(),
                "notes": self.field_notes.get().strip(),
                "last_oil_mileage": self.field_last_oil.get().strip(),
            }
            write_cars(self.session_email, user_cars)
            messagebox.showinfo("Success", "Vehicle updated successfully!")
        self.garage_screen()

    def save_account(self):
        if hasattr(self, "unit_var"):
            new_units = self.unit_var.get()
            self.unit_preference = new_units
            if self.session_email:
                set_units_for_user(self.session_email, new_units)
        messagebox.showinfo("Success", "Settings saved successfully!")
        self.garage_screen()

if __name__ == "__main__":
    create_storage()
    root = tk.Tk()
    root.title("MyGarage")
    root.geometry("1000x650")
    root.minsize(900, 550)
    ui = GarageUI(root)
    root.mainloop()