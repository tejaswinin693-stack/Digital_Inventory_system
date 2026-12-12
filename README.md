# Stationery Shop Manager (PWA)
**Digital Inventory and Sales Management System**

An installable Progressive Web App (PWA) built with **Python Flask**, **SQLite**, **HTML**, **CSS**, and **JavaScript** for small stationery shopkeepers.

## Features
- **Installable PWA:** Works like a native app on Android phones, tablets, and laptops.
- **Admin Login & Dashboard:** Total products, available stock, sales revenue, and low-stock alerts (`admin` / `admin123`).
- **Product & Inventory Management:** Add, edit, delete, and search products by ID or name.
- **Automatic Billing & Stock Deduction:** Prevents sales when stock is insufficient, calculates totals, and generates printable bills.
- **Daily Sales Reports & History:** Filter transactions by date or view all history.

---

## 1. How to Run Locally
1. Open PowerShell or Command Prompt in `Digital_Inventory_System`:
   ```powershell
   cd C:\Users\tejas\OneDrive\Desktop\Digital_Inventory_System
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Start the app:
   ```powershell
   python app.py
   ```
4. Open **Google Chrome** and go to: `http://127.0.0.1:5000`
5. Log in with:
   - **Username:** `admin`
   - **Password:** `admin123`

---

## 2. How to Install as an App (Chrome)
### On Laptop / Desktop (Windows / Mac):
1. Open `http://127.0.0.1:5000` (or your deployed HTTPS URL) in **Google Chrome**.
2. Click the **Install** icon (computer with down arrow) on the right side of the Chrome address bar, or open Chrome menu (`⋮`) → **Save and share** → **Install page as app...**
3. Click **Install** — **Stationery Shop Manager** will open in its own app window.

### On Android Phone:
1. Open your deployed **HTTPS** URL in **Chrome for Android**.
2. Tap the **⋮** menu (top right) → **Add to Home screen** / **Install app**.
3. Tap **Install**. The app icon will appear on your home screen.

---

## 3. How to Deploy Online (Gunicorn)
The project includes `Procfile` (`web: gunicorn app:app`), `requirements.txt` (with `gunicorn`), and reads the `PORT` environment variable automatically.
1. Push this folder to a GitHub repository.
2. Connect the repository to **Render**, **Railway**, or **Heroku**.
3. Set the Start Command to:
   ```bash
   gunicorn app:app
   ```
4. Once deployed, open the generated `https://...` URL in Chrome on your phone or laptop and install it!
