import requests
import json
import threading
import time

BASE_URL = "http://localhost:8080"


def get_all_employees():
    format_type = input("Format (json/xml): ").strip().lower() or "json"
    url = f"{BASE_URL}/employees?format={format_type}"
    response = requests.get(url)
    print(f"\nStatus: {response.status_code}")
    print(response.text)
    print("-" * 60)


def get_employee():
    emp_id = input("ID angajat: ").strip()
    format_type = input("Format (json/xml): ").strip().lower() or "json"
    url = f"{BASE_URL}/employee?id={emp_id}&format={format_type}"
    response = requests.get(url)
    print(f"\nStatus: {response.status_code}")
    print(response.text)
    print("-" * 60)


def add_employee():
    emp_id = input("ID nou: ").strip()
    name = input("Nume: ").strip()
    position = input("Funcție: ").strip()
    url = f"{BASE_URL}/employee?id={emp_id}&name={name}&position={position}"
    response = requests.put(url)
    print(f"\nStatus: {response.status_code}")
    print(response.text)
    print("-" * 60)


def modify_employee():
    emp_id = input("ID angajat de modificat: ").strip()
    position = input("Noua funcție: ").strip()
    data = {"id": emp_id, "position": position}
    url = f"{BASE_URL}/employee"
    response = requests.post(url, data=json.dumps(data))
    print(f"\nStatus: {response.status_code}")
    print(response.text)
    print("-" * 60)


def get_stats():
    url = f"{BASE_URL}/stats"
    try:
        response = requests.get(url, timeout=5)
        print(f"\nStatus: {response.status_code}")
        if response.status_code == 200:
            print(json.dumps(response.json(), indent=2))
        else:
            print(response.text)
    except Exception as e:
        print(f"Eroare la obținerea statisticilor: {e}")
    print("-" * 60)


# === Testare concurență =============================================

def get_employee_thread(emp_id, delay=0):
    """Funcție folosită de thread-uri pentru test."""
    time.sleep(delay)
    try:
        url = f"{BASE_URL}/employee?id={emp_id}&format=json"
        response = requests.get(url)
        print(f"[Thread-{emp_id}] Status: {response.status_code}, Răspuns: {response.text}")
    except Exception as e:
        print(f"[Thread-{emp_id}] Eroare: {e}")


def test_concurrency():
    print("\n=== TEST CONCURENȚĂ ===")
    num_requests = int(input("Câte cereri simultane vrei să trimiți? (ex: 5): "))

    threads = []
    start = time.time()

    for i in range(1, num_requests + 1):
        t = threading.Thread(target=get_employee_thread, args=(i, i * 0.2))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    elapsed = round(time.time() - start, 2)
    print(f"\nToate cererile au fost procesate în {elapsed} secunde.")
    print("-" * 60)


# === Meniu principal ================================================

def main_menu():
    while True:
        print("\n=== CLIENT PROXY MENU ===")
        print("1. Afișează toți angajații")
        print("2. Afișează un angajat după ID")
        print("3. Adaugă un angajat nou")
        print("4. Modifică un angajat existent")
        print("5. Ieșire")
        print("6. Testare concurență (multi-thread)")
        print("7. Afișează statistici proxy")

        choice = input("Alege o opțiune (1-7): ").strip()

        if choice == "1":
            get_all_employees()
        elif choice == "2":
            get_employee()
        elif choice == "3":
            add_employee()
        elif choice == "4":
            modify_employee()
        elif choice == "5":
            print("Ieșire din client...")
            break
        elif choice == "6":
            test_concurrency()
        elif choice == "7":
            get_stats()
        else:
            print("Opțiune invalidă! Încearcă din nou.")


if __name__ == "__main__":
    print("Conectare la proxy...\n")
    main_menu()
