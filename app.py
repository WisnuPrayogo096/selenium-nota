from flask import Flask, render_template, request, jsonify
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import re, time

app = Flask(__name__)

# ============================
# SETUP SELENIUM (1x saja)
# ============================
driver = webdriver.Chrome()
driver.get("http://10.18.3.69/skoring/cek-harga/")
wait = WebDriverWait(driver, 10)


# ============================
# PARSE RAW TEXT
# ============================
def parse_raw_text(raw):
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    header = lines[0]
    items = []

    for line in lines[1:]:
        m = re.match(r"(\d+)\s+(.+?)\s+Rp\s*([\d\.]+)", line)
        if not m:
            print("Skip:", line)
            continue

        qty = int(m.group(1))
        name = m.group(2)
        price = int(m.group(3).replace(".", ""))

        items.append({
            "quantity": qty,
            "name": name,
            "price": price,
        })

    return header, items


# ============================
# ROUTE UTAMA UI
# ============================
@app.route("/")
def index():
    return render_template("index.html")


# ============================
# ROUTE JALANKAN BOT
# ============================
@app.route("/run", methods=["POST"])
def run_bot():
    raw_text = request.form.get("raw_text", "").strip()

    if not raw_text:
        return jsonify({"status": "error", "message": "Raw text kosong!"})

    header, items = parse_raw_text(raw_text)

    # Isi NOTES
    notes = wait.until(EC.visibility_of_element_located(
        (By.CSS_SELECTOR, "textarea#notes, textarea[name='notes'], textarea.notes-field")
    ))
    notes.clear()
    notes.send_keys(header)

    # Isi produk
    for i, item in enumerate(items):
        try:
            qty = wait.until(EC.visibility_of_element_located(
                (By.CSS_SELECTOR, f"input[name='products[{i}][quantity]']")
            ))
            name = driver.find_element(By.CSS_SELECTOR, f"input[name='products[{i}][name]']")
            price = driver.find_element(By.CSS_SELECTOR, f"input[name='products[{i}][price]']")

            qty.clear(); qty.send_keys(str(item["quantity"]))
            name.clear(); name.send_keys(item["name"])
            price.clear(); price.send_keys(str(item["price"]))

        except Exception as e:
            return jsonify({"status": "error", "message": f"Error mengisi item ke-{i}: {e}"})

        # Tambah row
        if i < len(items) - 1:
            try:
                add_btn = driver.find_element(By.CSS_SELECTOR, "button.add-product")
                add_btn.click()
                time.sleep(0.4)
            except:
                pass

    return jsonify({"status": "success", "message": "Berhasil mengisi form"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
