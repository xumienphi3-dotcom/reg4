import random
import time
import re
import string
import logging
from concurrent.futures import ThreadPoolExecutor

# Cài đặt thư viện nếu chưa có
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    import os
    os.system("pip install selenium webdriver-manager")
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager

# --- CẤU HÌNH ---
logging.getLogger('selenium').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)

def get_chrome_options():
    """Cấu hình Chrome tối ưu cho Cloud Shell và Bypass cơ bản"""
    opts = Options()
    opts.add_argument("--headless=new") 
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--disable-popup-blocking")
    opts.add_argument("--window-size=375,812") # Kích thước màn hình iPhone X
    opts.add_argument("--lang=vi-VN") # Set ngôn ngữ Việt để dễ tìm element theo text
    
    # Fake User Agent Mobile xịn
    ua_list = [
        "Mozilla/5.0 (iPhone; CPU iPhone OS 16_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Mobile Safari/537.36",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    ]
    opts.add_argument(f"user-agent={random.choice(ua_list)}")
    
    # Bypass Automation check
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    
    return opts

def human_type(element, text):
    """Giả lập gõ phím"""
    element.click()
    for char in text:
        element.send_keys(char)
        time.sleep(random.uniform(0.05, 0.15))

def get_random_info():
    ho_list = ["Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu", "Vo", "Dang", "Bui", "Do"]
    ten_list = ["Nam", "Hung", "Tuan", "Dung", "Minh", "Hieu", "Phat", "Thanh", "Dat", "Khoa", "Long", "Duc"]
    
    ho = random.choice(ho_list)
    ten = random.choice(ten_list)
    
    # Email ảo outlook/hotmail random
    random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    email = f"{ten.lower()}{ho.lower()}.{random_str}@outlook.com"
    password = f"{ten.capitalize()}@{random.randint(10000, 99999)}"
    
    return ho, ten, email, password

def click_element_robust(driver, xpath_list):
    """Hàm click mạnh mẽ: Thử nhiều xpath, nếu fail thì dùng JS click"""
    for xpath in xpath_list:
        try:
            elm = WebDriverWait(driver, 3).until(EC.element_to_be_clickable((By.XPATH, xpath)))
            elm.click()
            return True
        except:
            continue
    
    # Fallback: Try JS Click vào xpath đầu tiên tìm thấy
    for xpath in xpath_list:
        try:
            elm = driver.find_element(By.XPATH, xpath)
            driver.execute_script("arguments[0].click();", elm)
            return True
        except:
            pass
    return False

def run_acc(index):
    driver = None
    try:
        # Setup Driver
        try:
            driver_path = ChromeDriverManager().install()
        except:
            driver_path = "/usr/bin/chromedriver"
            
        service = Service(executable_path=driver_path)
        driver = webdriver.Chrome(service=service, options=get_chrome_options())
        
        # Bypass JS Detect
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.navigator.chrome = { runtime: {} };
            """
        })
        
        ho, ten, email, password = get_random_info()
        print(f"[{index}] >>> Init: {email} | {password}")
        
        # 1. Vào trang Reg
        driver.get("https://m.facebook.com/reg/")
        time.sleep(random.uniform(3, 5))
        
        # Xử lý nút "Bắt đầu" nếu có (Giao diện mới)
        click_element_robust(driver, ["//button[contains(text(),'Bắt đầu')]", "//a[contains(@href, 'reg')]"])

        # 2. Điền Tên
        try:
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, 'firstname')))
            human_type(driver.find_element(By.NAME, 'firstname'), ten)
            human_type(driver.find_element(By.NAME, 'lastname'), ho)
            
            # Click Next
            click_element_robust(driver, [
                "//button[@value='Next']", 
                "//button[contains(text(), 'Tiếp')]", 
                "//button[contains(text(), 'Next')]"
            ])
            time.sleep(2)
        except Exception as e:
            print(f"[{index}] Lỗi Step Tên: {e}")
            return

        # 3. Ngày sinh (Thử chỉnh, nếu khó quá thì Next luôn vì FB tự random dc)
        try:
            WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "year")))
            # Chọn đại năm
            Select(driver.find_element(By.ID, "year")).select_by_value(str(random.randint(1998, 2003)))
            click_element_robust(driver, ["//button[@value='Next']", "//button[contains(text(), 'Tiếp')]"])
            time.sleep(2)
        except:
            pass # Bỏ qua nếu không load được datepicker

        # 4. Email / SĐT
        try:
            # Chọn chế độ đăng ký bằng Email nếu nó đang bắt nhập SĐT
            click_element_robust(driver, ["//a[contains(text(), 'hỉ email')]", "//div[contains(text(), 'email')]"])
            time.sleep(1)
            
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, 'reg_email__')))
            email_field = driver.find_element(By.NAME, 'reg_email__')
            email_field.clear()
            human_type(email_field, email)
            
            click_element_robust(driver, ["//button[@value='Next']", "//button[contains(text(), 'Tiếp')]"])
            time.sleep(2)
        except Exception as e:
            print(f"[{index}] Lỗi Step Email: {e}")
            return

        # 5. Giới tính
        try:
            # Chọn đại giới tính (thường là radio button hoặc label)
            sex_clicked = click_element_robust(driver, [
                "//input[@value='2']", 
                "//label[contains(text(), 'Nam')]", 
                "//span[contains(text(), 'Nam')]"
            ])
            if not sex_clicked:
                 # Nếu không click được thì next luôn
                 pass
                 
            click_element_robust(driver, ["//button[@value='Next']", "//button[contains(text(), 'Tiếp')]"])
            time.sleep(2)
        except: pass

        # 6. Mật khẩu
        try:
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, 'reg_passwd__')))
            pass_input = driver.find_element(By.NAME, 'reg_passwd__')
            human_type(pass_input, password)
            
            time.sleep(1)
            
            # --- QUAN TRỌNG: CLICK NÚT ĐĂNG KÝ (FIX LỖI CŨ TẠI ĐÂY) ---
            print(f"[{index}] Đang tìm nút Đăng Ký...")
            # Thử danh sách các loại nút có thể xuất hiện
            signup_selectors = [
                "//button[@name='submit']",
                "//button[contains(text(), 'Đăng ký')]",
                "//button[contains(text(), 'Sign Up')]",
                "//div[@role='button' and contains(text(), 'Đăng ký')]",
                "//button[@type='submit']" # Selector chung nhất
            ]
            
            if click_element_robust(driver, signup_selectors):
                print(f"[{index}] -> Đã bấm Đăng Ký.")
            else:
                # Cố gắng submit form trực tiếp nếu không click được nút
                pass_input.submit()
                print(f"[{index}] -> Đã gửi Form (Enter).")
                
            time.sleep(5) # Chờ FB xử lý
            
        except Exception as e:
            print(f"[{index}] Lỗi Step Password/Submit: {e}")
            return

        # 7. Check Thành Công (Lấy Cookie & UID)
        try:
            # Chờ chuyển hướng
            WebDriverWait(driver, 20).until(
                EC.any_of(
                    EC.url_contains("save-device"),
                    EC.url_contains("confirmemail"), # Ra bước nhập code là OK
                    EC.presence_of_element_located((By.NAME, 'c')),
                    EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'OK')]"))
                )
            )
            
            # Lấy Cookie
            cookies = driver.get_cookies()
            cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in cookies])
            
            # Lấy UID
            uid = "Unknown"
            if "c_user=" in cookie_str:
                uid = re.search(r'c_user=(\d+)', cookie_str).group(1)
            
            print(f"[{index}] ==> SUCCESS! UID: {uid}")
            
            with open("ACC_FB_LIVE.txt", "a") as f:
                f.write(f"{email}|{password}|{uid}|{cookie_str}\n")
                
        except:
            # Nếu không chuyển hướng nhưng URL thay đổi hoặc có cookie c_user thì vẫn tính
            cookies = driver.get_cookies()
            cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in cookies])
            if "c_user=" in cookie_str:
                uid = re.search(r'c_user=(\d+)', cookie_str).group(1)
                print(f"[{index}] ==> SUCCESS (Silent)! UID: {uid}")
                with open("ACC_FB_LIVE.txt", "a") as f:
                    f.write(f"{email}|{password}|{uid}|{cookie_str}\n")
            else:
                print(f"[{index}] ==> Checkpoint/Die (Do IP CloudShell).")
                
    except Exception as e:
        print(f"[{index}] Crash: {e}")
    finally:
        if driver: driver.quit()

def main():
    print("--- TOOL AUTO REG FB FIX (CHO CLOUD SHELL) ---")
    try:
        num = int(input("Nhập số luồng muốn chạy: "))
        loops = int(input("Nhập số acc muốn reg mỗi luồng: "))
        
        with ThreadPoolExecutor(max_workers=num) as executor:
            for i in range(num):
                # Chạy loop lần cho mỗi luồng (đơn giản hóa logic thread)
                for _ in range(loops):
                    executor.submit(run_acc, f"T{i}")
                    time.sleep(3) 
    except:
        print("Nhập sai số liệu.")

if __name__ == "__main__":
    main()
