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
from tkinter import messagebox

# Store the account info here
ACCOUNTS = "accounts.txt"
# Store the cars for each account here
CARS = "cars.txt"

# Encrypt the user's data
def compute_sha(text_value: str) -> str:
    # Return a sha_256 hex for the provided password
    return hashlib.sha256(text_value.encode("utf-8")).hexdigest()

# Create storage files if not found
def create_storage() -> None:
    if not os.path.exists(ACCOUNTS):
        open(ACCOUNTS, "w", encoding="utf-8").close()
    if not os.path.exists(CARS):
        open(CARS, "w", encoding="utf-8").close()

# Add a new account to the storage
def append_account(plain_email: str, plain_password: str, username: str) -> None:
    # Encrypt the email and password
    hashed_email = compute_sha(plain_email)
    hashed_password = compute_sha(plain_password)
    # When the users account is created
    creation_date = datetime.date.today().isoformat()
    # Save all the user data on one line in storage
    account_line = ",".join([hashed_email, hashed_password, username, creation_date, plain_email])
    with open(ACCOUNTS, "a", encoding="utf-8") as file_handle:
        file_handle.write(account_line + "\n")

# Find a users account by email
def get_account(plain_email: str):
    target_email = compute_sha(plain_email)
    # If no storage file is found
    if not os.path.exists(ACCOUNTS):
        return (False, "", "", "", "", "")
    with open(ACCOUNTS, "r", encoding="utf-8") as file_handle:
        for line in file_handle:
            line_stripped = line.rstrip("\n")
            line_fields = line_stripped.split(",")
            if len(line_fields) >= 5:
                line_hashed_email = line_fields[0]
                line_hashed_password = line_fields[1]
                line_username = line_fields[2]
                line_creation_date = line_fields[3]
                line_plain_email = line_fields[4]
                # If we find the target email, return all data
                if line_hashed_email == target_email:
                    return(True, line_username, line_creation_date, line_plain_email, line_hashed_email, line_hashed_password)
    # Otherwise we didnt find the email
    return (False, "", "", "", "", "")


# Check if email exists in database and password matches
def credential_check(plain_email: str, plain_password: str) -> bool:
    account = get_account(plain_email)
    account_found = account[0]
    stored_hash_password = account[5]
    if not account_found:
        return False
    return compute_sha(plain_password) == stored_hash_password

# Update the username for a given email
def set_username(plain_email: str, new_username: str) -> None:
    target_email = compute_sha(plain_email)
    update_lines = []
    with open(ACCOUNTS, "r", encoding="utf-8") as file_handle:
        for line in file_handle:
            line_stripped = line.rstrip("\n")
            line_fields = line_stripped.split(",")
            if len(line_fields) >= 5 and line_fields[0] == target_email:
                line_fields[2] = new_username
                line_stripped = ",".join(line_fields)
            update_lines.append(line_stripped)
    with open(ACCOUNTS, "w", encoding="utf-8") as file_handle:
        for updated_line in update_lines:
            file_handle.write(updated_line + "\n")

# Update the password for a given email
def set_password(plain_email: str, new_plain_password: str) -> None:
    target_email = compute_sha(plain_email)
    new_hashed_password = compute_sha(new_plain_password)
    update_lines = []
    with open(ACCOUNTS, "r", encoding="utf-8") as file_handle:
        for line in file_handle:
            line_stripped = line.rstrip("\n")
            line_fields = line.stripped.split(",")
            if len(line_fields) >= 5 and line_fields[0] == target_email:
                line_fields[1] = new_hashed_password
                line_stripped = ",".join(line_fields)
            update_lines.append(line.stripped)
    with open(ACCOUNTS, "w", encoding="utf-8") as file_handle:
        for updated_line in update_lines:
            file_handle.write(updated_line + "\n")

# Add a new car to the owners record
def add_car(plain_email: str, make: str, model: str, year: str, mileage: str, notes: str) -> None:
    owner_email = compute_sha(plain_email)
    car_line = ",".join([owner_email, make, model, str(year), str(mileage), notes])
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
            line_fields = line_stripped.split(",", 5)
            if len(line_fields) >= 6:
                line_owner = line_fields[0]
                if line_owner == owner_email:
                    car_record = {
                        "make": line_fields[1],
                        "model": line_fields[2],
                        "year": line_fields[3],
                        "mileage": line_fields[4],
                        "notes": line_fields[5],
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
                line_fields = line_stripped.split(",", 5)
                if len(line_fields) >= 6 and line_fields[0] == owner_email:
                    continue
                preserve_lines.append(line_stripped)
    for car in user_cars:
        new_line = ",".join([
            owner_email,
            car["make"],
            car["model"],
            str(car["year"]),
            str(car["mileage"]),
            car["notes"],
        ])
        preserve_lines.append(new_line)
    with open(CARS, "w", encoding="utf-8") as file_handle:
        for out_line in preserve_lines:
            file_handle.write(out_line + "\n")

# GUI setup for mygarage
class GarageUI:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MyGarage")
        self.session_email = None
        self.session_username = ""
        create_storage()
        self.welcome_screen()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def welcome_screen(self):
        self.clear_window()
        tk.Label(self.root, text="Welcome to MyGarage", font=("Arial", 16)).pack(pady=(10, 6))

        # Login section
        tk.Label(self.root, text="Email:").pack()
        self.input_email = tk.Entry(self.root, width=40)
        self.input_email.pack(pady=2)

        tk.Label(self.root, text="Password:").pack()
        self.input_password = tk.Entry(self.root, show="*", width=40)
        self.input_password.pack(pady=2)

        button_row = tk.Frame(self.root)
        button_row.pack(pady=8)
        tk.Button(button_row, text="Login", command=self.login).grid(row=0, column=0, padx=5)
        tk.Button(button_row, text="Create Account", command=self.registration_screen).grid(row=0, column=1, padx=5)
        tk.Button(self.root, text="Help", command=self.help_screen).pack(pady=6)

        # Explanation section (moved to bottom)
        info = tk.Frame(self.root, bd=1, relief="groove", padx=10, pady=8)
        info.pack(fill="x", padx=10, pady=(15, 10))
        tk.Label(info, text="What this app does", font=("Arial", 12, "bold")).pack(anchor="w")
        tk.Label(
            info,
            text=(
                "MyGarage helps you organize your vehicles in one place. "
                "After logging in or creating an account, you can add car details such as make, model, "
                "year, mileage, and maintenance notes—all saved securely on your device."
            ),
            justify="left", wraplength=760
        ).pack(anchor="w")


    def registration_screen(self):
        self.clear_window()
        tk.Label(self.root, text="Create Your Account", font=("Arial", 16)).pack(pady=10)
        tk.Label(self.root, text="Email:").pack()
        self.reg_email = tk.Entry(self.root, width=40)
        self.reg_email.pack(pady=2)
        tk.Label(self.root, text="Username:").pack()
        self.reg_username = tk.Entry(self.root, width=40)
        self.reg_username.pack(pady=2)
        tk.Label(self.root, text="Password:").pack()
        self.reg_password = tk.Entry(self.root, show="*", width=40)
        self.reg_password.pack(pady=2)
        tk.Label(self.root, text="Confirm Password:").pack()
        self.reg_confirm = tk.Entry(self.root, show="*", width=40)
        self.reg_confirm.pack(pady=2)

        button_row = tk.Frame(self.root)
        button_row.pack(pady=8)
        tk.Button(button_row, text="Create", command=self.create_account).grid(row=0, column=0, padx=5)
        tk.Button(button_row, text="Back", command=self.welcome_screen).grid(row=0, column=1, padx=5)

        # Data handling explanation (bottom)
        info = tk.Frame(self.root, bd=1, relief="groove", padx=10, pady=8)
        info.pack(fill="x", padx=10, pady=(15, 10))
        tk.Label(info, text="How your data is stored", font=("Arial", 12, "bold")).pack(anchor="w")
        tk.Label(
            info,
            text=(
                "Your account information is stored locally on this computer only. "
                "Passwords and emails are hashed using SHA-256 before saving, ensuring your data "
                "is never stored in plain text. No personal information is shared online."
        ),
        justify="left", wraplength=760
    ).pack(anchor="w")


    def garage_screen(self):
        self.clear_window()
        header = tk.Frame(self.root)
        header.pack(fill="x", pady=4)
        tk.Label(header, text=f"Garage Profile - {self.session_username}", font=("Arial", 16)).pack(side="left", padx=8)
        tk.Button(header, text="Account Info", command=self.account_info_screen).pack(side="right", padx=4)
        tk.Button(header, text="Help", command=self.help_screen).pack(side="right", padx=4)
        tk.Button(header, text="Logout", command=self.logout).pack(side="right", padx=4)
        tk.Label(self.root, text="Your Cars:").pack(pady=4)
        self.cars_listbox = tk.Listbox(self.root, width=60)
        self.cars_listbox.pack()
        user_cars = get_car(self.session_email)
        for car_record in user_cars:
            row_text = f"{car_record['make']} {car_record['model']} | {car_record['year']} | {car_record['mileage']} miles"
            self.cars_listbox.insert(tk.END, row_text)

        button_row = tk.Frame(self.root)
        button_row.pack(pady=8)
        tk.Button(button_row, text="Add Car", command=self.add_car_screen).grid(row=0, column=0, padx=5)
        tk.Button(button_row, text="View / Update Selected", command=self.selected_car_screen).grid(row=0, column=1, padx=5)

    def add_car_screen(self):
        self.clear_window()
        tk.Label(self.root, text="Add a Car", font=("Arial", 16)).pack(pady=10)
        tk.Label(self.root, text="Make:").pack()
        self.field_make = tk.Entry(self.root, width=40)
        self.field_make.pack(pady=2)
        tk.Label(self.root, text="Model:").pack()
        self.field_model = tk.Entry(self.root, width=40)
        self.field_model.pack(pady=2)
        tk.Label(self.root, text="Year:").pack()
        self.field_year = tk.Entry(self.root, width=20)
        self.field_year.pack(pady=2)
        tk.Label(self.root, text="Mileage:").pack()
        self.field_mileage = tk.Entry(self.root, width=20)
        self.field_mileage.pack(pady=2)
        tk.Label(self.root, text="Service Notes:").pack()
        self.field_notes = tk.Entry(self.root, width=60)
        self.field_notes.pack(pady=2)
        button_row = tk.Frame(self.root)
        button_row.pack(pady=8)
        tk.Button(button_row, text="Save Car", command=self.save_new_car).grid(row=0, column=0, padx=5)
        tk.Button(button_row, text="Back", command=self.garage_screen).grid(row=0, column=0, padx=5)

    def selected_car_screen(self):
        selection_index = self.cars_listbox.curselection()
        if not selection_index:
            messagebox.showerror("Error", "Select a car first")
            return
        self.selected_car_index = selection_index[0]
        user_cars = get_car(self.session_email)
        selected_car_dict = user_cars[self.selected_car_index]
        self.edit_car_screen(selected_car_dict)

    def edit_car_screen(self, car_dict: dict):
        self.clear_window()
        tk.Label(self.root, text="View / Update Car Information", font=("Arial", 16)).pack(pady=10)
        tk.Label(self.root, text="Make:").pack()
        self.field_make = tk.Entry(self.root, width=40)
        self.field_make.insert(0, car_dict["make"])
        self.field_make.pack(pady=2)
        tk.Label(self.root, text="Model:").pack()
        self.field_model = tk.Entry(self.root, width=40)
        self.field_model.insert(0, car_dict["model"])
        self.field_model.pack(pady=2)
        tk.Label(self.root, text="Year:").pack()
        self.field_year = tk.Entry(self.root, width=20)
        self.field_year.insert(0, car_dict["year"])
        self.field_year.pack(pady=2)
        tk.Label(self.root, text="Mileage:").pack()
        self.field_mileage = tk.Entry(self.root, width=20)
        self.field_mileage.insert(0, car_dict["mileage"])
        self.field_mileage.pack(pady=2)
        button_row = tk.Frame(self.root)
        button_row.pack(pady=8)
        tk.Button(button_row, text="Save Changes", command=self.save_car_changes).grid(row=0, column=0, padx=5)
        tk.Button(button_row, text="Back", command=self.garage_screen).grid(row=0, column=1, padx=5)
        
    def account_info_screen(self):
        self.clear_window()
        tk.Label(self.root, text="Account Information", font=("Arial", 16)).pack(pady=10)
        tk.Label(self.root, text="Username:").pack()
        self.field_username = tk.Entry(self.root, width=40)
        self.field_username.insert(0, self.session_username)
        self.field_username.pack(pady=2)
        tk.Label(self.root, text=f"Email: {self.session_email}").pack(pady=2)
        tk.Label(self.root, text="Change Password (optional):").pack()
        self.field_new_password = tk.Entry(self.root, show="*", width=40)
        self.field_new_password.pack(pady=2)
        account = get_account(self.session_email)
        account_found = account[0]
        creation_date = account[3]
        if account_found:
            tk.Label(self.root, text=f"Account Created: {creation_date}").pack(pady=2)

        button_row = tk.Frame(self.root)
        button_row.pack(pady=8)
        tk.Button(button_row, text="Save", command=self.save_account).grid(row=0, column= 0, padx=5)
        tk.Button(button_row, text="Back", command=self.garage_screen).grid(row=0, column= 1, padx=5)

    def help_screen(self):
        self.clear_window()
        tk.Label(self.root, text="Help & Information", font=("Arial", 16)).pack(pady=10)
        help_text = (
            "Add a car: Garage -> Add Car\n"
            "Update mileage/notes: Select a car -> View / Update\n"
            "Change account details: Account Info\n"
            "Support: support@garagemanager.com"
        )
        tk.Label(self.root, text=help_text, justify="left").pack(padx=10, pady=10)
        back_target = self.garage_screen if self.session_email else self.welcome_screen
        tk.Button(self.root, text="Back", command=back_target).pack(pady=6)

    def login(self):
        entered_email = self.input_email.get().strip()
        entered_password = self.input_password.get().strip()
        if not entered_email or not entered_password:
            messagebox.showerror("Error", "Email and password are required")
            return
        if not credential_check(entered_email, entered_password):
            messagebox.showerror("Error", "Invalid email or password")
            return
        account = get_account(entered_email)
        account_found = account[0]
        username = account[1]
        self.session_email = entered_email
        self.session_username = username if account_found else ""
        self.garage_screen()

    def create_account(self):
        new_email = self.reg_email.get().strip()
        new_username = self.reg_username.get().strip()
        new_password = self.reg_password.get().strip()
        new_password_confirmation = self.reg_confirm.get().strip()

        if not new_email or not new_username or not new_password or not new_password_confirmation:
            messagebox.showerror("Error", "All fields are required.")
            return
        if new_password != new_password_confirmation:
            messagebox.showerror("Error", "Passwords do not match.")
            return
        account = get_account(new_email)
        account_found = account[0]
        if account_found:
            messagebox.showerror("Error", "Account already exists.")
            return
        append_account(new_email, new_password, new_username)
        self.session_email = new_email
        self.session_username = new_username
        messagebox.showerror("Success", "Account created.")
        self.garage_screen()

    def logout(self):
        confirm = messagebox.askyesno("Logout", "Are you sure you want to logout?")
        if confirm:
            self.session_email = None
            self.session_username = ""
            self.welcome_screen()

    def save_new_car(self):
        car_make_value = self.field_make.get().strip()
        car_model_value = self.field_model.get().strip()
        car_year_value = self.field_year.get().strip()
        car_mileage_value = self.field_mileage.get().strip()
        car_notes_value = self.field_notes.get().strip()

        if not car_make_value or not car_model_value or not car_year_value or not car_mileage_value:
            messagebox.showerror("Error", "Make, model, year, and mileage are required.")
            return
        add_car(self.session_email, car_make_value, car_model_value, car_year_value, car_mileage_value, car_notes_value)
        messagebox.showinfo("Saved", "Car added.")
        self.garage_screen()

    def save_car_changes(self):
        user_cars = get_car(self.session_email)
        if 0 <= getattr(self, "selected_car_index", -1) < len(user_cars):
            user_cars[self.selected_car_index] = {
                "make": self.field_make.get().strip(),
                "model": self.field_model.get().strip(),
                "year": self.field_year.get().strip(),
                "mileage": self.field_mileage.get().strip(),
                "notes": self.field_mileage.get().strip(),
            }
            write_cars(self.session_email, user_cars)
            messagebox.showinfo("Saved", "Car updated.")
        self.garage_screen()

    def save_account(self):
        new_username_value = self.field_username.get().strip()
        if new_username_value and new_username_value != self.session_username:
            set_username(self.session_email, new_username_value)
            self.session_username = new_username_value
        new_password_value = self.field_new_password.get().strip()
        if new_password_value:
            set_password(self.session_email, new_password_value)
        messagebox.showinfo("Saved", "Account changes saved.")
        self.garage_screen()

if __name__ == "__main__":
    create_storage()
    root = tk.Tk()
    root.title("MyGarage")
    root.geometry("1000x650")
    root.minsize(900, 550)
    ui = GarageUI(root)
    root.mainloop()