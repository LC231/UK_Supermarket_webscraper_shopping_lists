import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
from fuzzywuzzy import process

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pandas as pd

# ---------------- Known items for fuzzy OCR matching ----------------
known_items = ["milk", "bread", "eggs", "butter", "cheese"]

# ---------------- OCR / Image Handling ----------------
def preprocess_image(image_path):
    img = Image.open(image_path).convert("L")  # grayscale
    img = img.filter(ImageFilter.SHARPEN)
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2)
    return img

def ocr_handwritten_list(image_path, known_items=None):
    img = preprocess_image(image_path)
    raw_text = pytesseract.image_to_string(img, config="--psm 6")
    lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
    if known_items:
        cleaned = [process.extractOne(line, known_items)[0] for line in lines]
        return cleaned
    return lines

def get_shopping_list(input_source, known_items=None):
    if isinstance(input_source, list):
        return input_source
    elif isinstance(input_source, str) and os.path.exists(input_source):
        return ocr_handwritten_list(input_source, known_items)
    else:
        raise ValueError("Invalid input: must be a list of items or path to an image file.")

# ---------------- Selenium / Scraping ----------------
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.70 Safari/537.36",
]

def init_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    ua = random.choice(USER_AGENTS)
    options.add_argument(f"user-agent={ua}")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def random_delay(min_s=1, max_s=3):
    time.sleep(random.uniform(min_s, max_s))

# ---------------- Scraper functions ----------------
def search_tesco(product):
    driver = init_driver()
    driver.get("https://www.tesco.com/groceries/en-GB/")
    random_delay()
    driver.find_element(By.ID, "search-input").send_keys(product + Keys.RETURN)
    random_delay(2, 4)
    results = []
    items = driver.find_elements(By.CSS_SELECTOR, ".product-list--list-item")[:3]
    for item in items:
        try:
            title = item.find_element(By.CSS_SELECTOR, ".styled__Text-sc-1xbujuz-1").text
            price = item.find_element(By.CSS_SELECTOR, ".styled__Text-sc-1xbujuz-1.styled__Text-sc-1xbujuz-2").text
            results.append({"title": title, "price": price})
        except: continue
    driver.quit()
    return results

def search_asda(product):
    driver = init_driver()
    driver.get("https://groceries.asda.com/")
    random_delay()
    driver.find_element(By.ID, "search").send_keys(product + Keys.RETURN)
    random_delay(2, 4)
    results = []
    items = driver.find_elements(By.CSS_SELECTOR, ".co-product")[:3]
    for item in items:
        try:
            title = item.find_element(By.CSS_SELECTOR, ".co-product__title").text
            price = item.find_element(By.CSS_SELECTOR, ".co-product__price").text
            results.append({"title": title, "price": price})
        except: continue
    driver.quit()
    return results

def search_mands(product):
    driver = init_driver()
    driver.get("https://www.marksandspencer.com/l/groceries")
    random_delay()
    driver.find_element(By.NAME, "q").send_keys(product + Keys.RETURN)
    random_delay(2, 4)
    results = []
    items = driver.find_elements(By.CSS_SELECTOR, "li[data-test-id='product-list-item']")[:3]
    for item in items:
        try:
            title = item.find_element(By.CSS_SELECTOR, "a[data-test-id='product-tile-title']").text
            price = item.find_element(By.CSS_SELECTOR, "span[data-test-id='product-tile-price']").text
            results.append({"title": title, "price": price})
        except: continue
    driver.quit()
    return results

def search_sainsburys(product):
    driver = init_driver()
    driver.get("https://www.sainsburys.co.uk/shop/gb/groceries")
    random_delay()
    driver.find_element(By.ID, "search").send_keys(product + Keys.RETURN)
    random_delay(2,4)
    results = []
    items = driver.find_elements(By.CSS_SELECTOR, "li.product")[:3]
    for item in items:
        try:
            title = item.find_element(By.CSS_SELECTOR, "h3.productName").text
            price = item.find_element(By.CSS_SELECTOR, "div.pricePerUnit").text
            results.append({"title": title, "price": price})
        except: continue
    driver.quit()
    return results

def search_morrisons(product):
    driver = init_driver()
    driver.get("https://groceries.morrisons.com/")
    random_delay()
    driver.find_element(By.ID, "search").send_keys(product + Keys.RETURN)
    random_delay(2,4)
    results = []
    items = driver.find_elements(By.CSS_SELECTOR, "li.product")[:3]
    for item in items:
        try:
            title = item.find_element(By.CSS_SELECTOR, "a.productName").text
            price = item.find_element(By.CSS_SELECTOR, "span.pricePerUnit").text
            results.append({"title": title, "price": price})
        except: continue
    driver.quit()
    return results

def search_waitrose(product):
    driver = init_driver()
    driver.get("https://www.waitrose.com/ecom/shop/browse/groceries")
    random_delay()
    driver.find_element(By.NAME, "searchTerm").send_keys(product + Keys.RETURN)
    random_delay(2,4)
    results = []
    items = driver.find_elements(By.CSS_SELECTOR, "li.product-tile")[:3]
    for item in items:
        try:
            title = item.find_element(By.CSS_SELECTOR, "a.product-title").text
            price = item.find_element(By.CSS_SELECTOR, "span.price").text
            results.append({"title": title, "price": price})
        except: continue
    driver.quit()
    return results

def search_iceland(product):
    driver = init_driver()
    driver.get("https://www.iceland.co.uk/")
    random_delay()
    driver.find_element(By.ID, "search-box").send_keys(product + Keys.RETURN)
    random_delay(2,4)
    results = []
    items = driver.find_elements(By.CSS_SELECTOR, "li.product")[:3]
    for item in items:
        try:
            title = item.find_element(By.CSS_SELECTOR, "h3.product-title").text
            price = item.find_element(By.CSS_SELECTOR, "span.price").text
            results.append({"title": title, "price": price})
        except: continue
    driver.quit()
    return results

# ---------------- Retry wrapper ----------------
def with_retries(func, product, retries=3, delay=2):
    for attempt in range(1, retries + 1):
        try:
            return func(product)
        except Exception as e:
            if attempt < retries:
                time.sleep(delay * attempt)
            else:
                return f"Error after {retries} attempts: {e}"

def scrape_product_store(product, store):
    mapping = {
        "Tesco": search_tesco,
        "Asda": search_asda,
        "M&S": search_mands,
        "Sainsbury's": search_sainsburys,
        "Morrisons": search_morrisons,
        "Waitrose": search_waitrose,
        "Iceland": search_iceland
    }
    return product, store, with_retries(mapping[store], product)

def check_shopping_list(shopping_list):
    stores = ["Tesco", "Asda", "M&S", "Sainsbury's", "Morrisons", "Waitrose", "Iceland"]
    output = {p: {} for p in shopping_list}
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(scrape_product_store, product, store)
                   for product in shopping_list for store in stores]
        for future in as_completed(futures):
            product, store, result = future.result()
            output[product][store] = result
    return output

# ---------------- GUI ----------------
class ShoppingScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("UK Grocery Price Scraper")
        self.root.geometry("1000x600")

        self.input_label = tk.Label(root, text="Type shopping items (one per line):")
        self.input_label.pack()
        self.text_area = tk.Text(root, height=8)
        self.text_area.pack(fill="x", padx=10)

        self.file_btn = tk.Button(root, text="Upload handwritten list image", command=self.upload_file)
        self.file_btn.pack(pady=5)
        self.file_path = None

        self.run_btn = tk.Button(root, text="Check Prices", command=self.run_scraper)
        self.run_btn.pack(pady=5)

        self.save_btn = tk.Button(root, text="Save Results to Excel", command=self.save_to_excel)
        self.save_btn.pack(pady=5)
        self.scrape_data = None

        self.tree_frame = tk.Frame(root)
        self.tree_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self.tree = ttk.Treeview(self.tree_frame, columns=("Product", "Store", "Rank", "Item Name", "Price"), show="headings")
        for col in ("Product", "Store", "Rank", "Item Name", "Price"):
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="w", width=180)
        self.tree.pack(fill="both", expand=True, side="left")
        self.scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=self.scrollbar.set)
        self.scrollbar.pack(side="right", fill="y")

    def upload_file(self):
        self.file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.bmp")])
        if self.file_path:
            messagebox.showinfo("File selected", f"Selected: {self.file_path}")
            self.text_area.delete("1.0", tk.END)

    def run_scraper(self):
        self.tree.delete(*self.tree.get_children())
        if self.file_path:
            try:
                shopping_list = get_shopping_list(self.file_path, known_items)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to read image: {e}")
                return
        else:
            typed_text = self.text_area.get("1.0", tk.END).strip()
            if not typed_text:
                messagebox.showwarning("No input", "Please type items or upload a photo.")
                return
            shopping_list = [line.strip() for line in typed_text.split("\n") if line.strip()]

        self.scrape_data = check_shopping_list(shopping_list)

        for product, stores in self.scrape_data.items():
            for store, items in stores.items():
                if isinstance(items, list) and items:
                    for i, item in enumerate(items, start=1):
                        self.tree.insert("", "end", values=(product, store, i, item['title'], item['price']))
                else:
                    self.tree.insert("", "end", values=(product, store, "", str(items), ""))

    def save_to_excel(self):
        if not self.scrape_data:
            messagebox.showwarning("No data", "Run the scraper first.")
            return

        rows = []
        for product, stores in self.scrape_data.items():
            for store, items in stores.items():
                if isinstance(items, list) and items:
                    for i, item in enumerate(items, start=1):
                        rows.append({
                            "Product": product,
                            "Store": store,
                            "Result Rank": i,
                            "Item Name": item['title'],
                            "Price": item['price']
                        })
                else:
                    rows.append({
                        "Product": product,
                        "Store": store,
                        "Result Rank": "",
                        "Item Name": str(items),
                        "Price": ""
                    })
        df = pd.DataFrame(rows)
        file_path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if file_path:
            df.to_excel(file_path, index=False)
            messagebox.showinfo("Saved", f"Results saved to {file_path}")


# ---------------- Run GUI ----------------
if __name__ == "__main__":
    root = tk.Tk()
    gui = ShoppingScraperGUI(root)
    root.mainloop()
