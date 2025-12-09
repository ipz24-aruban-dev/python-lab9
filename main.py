import psycopg2
from psycopg2 import Error
from tabulate import tabulate

DB_CONFIG = {
    "host": "localhost",
    "user": "user",
    "password": "password",
    "database": "phone_station",
    "port": "5433"
}

def create_connection():
    try:
        connection = psycopg2.connect(**DB_CONFIG)
        return connection
    except (Exception, Error) as error:
        print(f"Помилка при підключенні до PostgreSQL: {error}")
        return None

def execute_query(connection, query, data=None):
    cursor = connection.cursor()
    try:
        if data:
            cursor.execute(query, data)
        else:
            cursor.execute(query)
        connection.commit()
    except (Exception, Error) as error:
        print(f"Помилка при виконанні запиту: {error}")

def execute_read_query(connection, query, params=None):
    cursor = connection.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        result = cursor.fetchall()
        headers = [desc[0] for desc in cursor.description]
        return result, headers
    except (Exception, Error) as error:
        print(f"Помилка при зчитуванні даних: {error}")
        return [], []

def print_table(title, data, headers):
    print(f"\n--- {title} ---")
    print(tabulate(data, headers=headers, tablefmt="grid"))

def main():
    conn = create_connection()
    if conn is None:
        return

    # --- 1. СТВОРЕННЯ ТАБЛИЦЬ ---
    create_tables_sql = [
        """
        DROP TABLE IF EXISTS calls;
        DROP TABLE IF EXISTS phones;
        DROP TABLE IF EXISTS tariffs;
        DROP TABLE IF EXISTS clients;
        """,
        """
        CREATE TABLE clients (
            client_id SERIAL PRIMARY KEY,
            client_type VARCHAR(20) CHECK (client_type IN ('відомство', 'фізична особа')),
            address VARCHAR(255),
            last_name VARCHAR(50) NOT NULL,
            first_name VARCHAR(50),
            patronymic VARCHAR(50)
        );
        """,
        """
        CREATE TABLE tariffs (
            tariff_id SERIAL PRIMARY KEY,
            call_type VARCHAR(50),
            cost_per_min DECIMAL(10, 2) NOT NULL
        );
        """,
        """
        CREATE TABLE phones (
            phone_number VARCHAR(15) PRIMARY KEY,
            client_id INTEGER REFERENCES clients(client_id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE calls (
            call_id SERIAL PRIMARY KEY,
            call_date DATE NOT NULL,
            phone_number VARCHAR(15) REFERENCES phones(phone_number) ON DELETE CASCADE,
            duration INTEGER CHECK (duration > 0),
            tariff_id INTEGER REFERENCES tariffs(tariff_id)
        );
        """
    ]

    print("Створення таблиць...")
    for query in create_tables_sql:
        execute_query(conn, query)

    # --- 2. ЗАПОВНЕННЯ ДАНИМИ ---
    # 5 Клієнтів
    clients_data = [
        ('фізична особа', 'Київ, вул. Хрещатик 1', 'Петренко', 'Іван', 'Іванович'),
        ('відомство', 'Київ, вул. Банкова 10', 'ТОВ "Рога"', None, None),
        ('фізична особа', 'Львів, пл. Ринок 5', 'Коваль', 'Марія', 'Петрівна'),
        ('фізична особа', 'Одеса, вул. Дерибасівська 3', 'Сидоренко', 'Олексій', 'Миколайович'),
        ('відомство', 'Харків, вул. Сумська 12', 'ПП "АйТі"', None, None)
    ]
    for client in clients_data:
        execute_query(conn, "INSERT INTO clients (client_type, address, last_name, first_name, patronymic) VALUES (%s, %s, %s, %s, %s)", client)

    # Тарифи
    tariffs_data = [
        ('Внутрішній', 0.50),
        ('Міжміський', 2.50),
        ('Мобільний', 1.50)
    ]
    for tariff in tariffs_data:
        execute_query(conn, "INSERT INTO tariffs (call_type, cost_per_min) VALUES (%s, %s)", tariff)

    # 7 Телефонів
    phones_data = [
        ('044-111-22-33', 1), ('044-555-66-77', 2), ('032-999-88-77', 3),
        ('048-111-11-11', 4), ('057-222-22-22', 5), ('044-333-44-55', 1),
        ('032-777-77-77', 3)
    ]
    for phone in phones_data:
        execute_query(conn, "INSERT INTO phones (phone_number, client_id) VALUES (%s, %s)", phone)

    # 20 Розмов
    calls_data = [
        ('2023-10-01', '044-111-22-33', 10, 1), ('2023-10-02', '044-111-22-33', 5, 3),
        ('2023-10-03', '044-555-66-77', 20, 2), ('2023-10-03', '032-999-88-77', 2, 1),
        ('2023-10-04', '048-111-11-11', 15, 3), ('2023-10-05', '057-222-22-22', 30, 2),
        ('2023-10-06', '044-333-44-55', 7, 1),  ('2023-10-07', '032-777-77-77', 12, 3),
        ('2023-10-08', '044-111-22-33', 3, 1),  ('2023-10-09', '044-555-66-77', 45, 2),
        ('2023-10-10', '032-999-88-77', 8, 3),  ('2023-10-11', '048-111-11-11', 4, 1),
        ('2023-10-12', '057-222-22-22', 60, 2), ('2023-10-13', '044-333-44-55', 9, 3),
        ('2023-10-14', '032-777-77-77', 11, 1), ('2023-10-15', '044-111-22-33', 2, 2),
        ('2023-10-16', '044-555-66-77', 14, 3), ('2023-10-17', '032-999-88-77', 6, 1),
        ('2023-10-18', '048-111-11-11', 25, 2), ('2023-10-19', '057-222-22-22', 5, 3)
    ]
    for call in calls_data:
        execute_query(conn, "INSERT INTO calls (call_date, phone_number, duration, tariff_id) VALUES (%s, %s, %s, %s)", call)
    
    print("Дані успішно заповнені!\n")

    # --- 3. ВИКОНАННЯ ЗАПИТІВ ---

    # 3.1 Всі таблиці
    for table in ['clients', 'tariffs', 'phones', 'calls']:
        data, headers = execute_read_query(conn, f"SELECT * FROM {table}")
        print_table(f"Таблиця: {table}", data, headers)

    # 3.2 Відобразити всіх клієнтів (фізичні особи), сортування по прізвищу
    q1 = "SELECT * FROM clients WHERE client_type = 'фізична особа' ORDER BY last_name"
    data, headers = execute_read_query(conn, q1)
    print_table("Клієнти (фізичні особи)", data, headers)

    # 3.3 Кількість фіз. осіб та відомств (Підсумковий запит)
    q2 = "SELECT client_type, COUNT(*) as count FROM clients GROUP BY client_type"
    data, headers = execute_read_query(conn, q2)
    print_table("Кількість клієнтів за типом", data, headers)

    # 3.4 Вартість кожної розмови (Обчислювальне поле)
    q3 = """
    SELECT c.call_id, c.phone_number, c.duration, t.call_type, t.cost_per_min, 
           (c.duration * t.cost_per_min) as total_cost
    FROM calls c
    JOIN tariffs t ON c.tariff_id = t.tariff_id
    """
    data, headers = execute_read_query(conn, q3)
    print_table("Вартість кожної розмови", data, headers)

    # 3.5 Список розмов з обраним типом дзвінка (Запит з параметром)
    # Для демонстрації візьмемо параметр 'Мобільний'
    selected_type = 'Мобільний' # Можна зробити input("Введіть тип дзвінка: ")
    q4 = """
    SELECT c.*, t.call_type 
    FROM calls c 
    JOIN tariffs t ON c.tariff_id = t.tariff_id 
    WHERE t.call_type = %s
    """
    data, headers = execute_read_query(conn, q4, (selected_type,))
    print_table(f"Розмови з типом: {selected_type}", data, headers)

    # 3.6 Загальна вартість розмов для кожного клієнта
    q5 = """
    SELECT cl.last_name, SUM(c.duration * t.cost_per_min) as total_spent
    FROM clients cl
    JOIN phones p ON cl.client_id = p.client_id
    JOIN calls c ON p.phone_number = c.phone_number
    JOIN tariffs t ON c.tariff_id = t.tariff_id
    GROUP BY cl.last_name
    """
    data, headers = execute_read_query(conn, q5)
    print_table("Загальна вартість розмов по клієнтах", data, headers)

    # 3.7 Кількість хвилин кожного типу дзвінків для кожного клієнта (Перехресний/Pivot запит)
    q6 = """
    SELECT 
        cl.last_name,
        SUM(CASE WHEN t.call_type = 'Внутрішній' THEN c.duration ELSE 0 END) as internal_mins,
        SUM(CASE WHEN t.call_type = 'Міжміський' THEN c.duration ELSE 0 END) as intercity_mins,
        SUM(CASE WHEN t.call_type = 'Мобільний' THEN c.duration ELSE 0 END) as mobile_mins
    FROM clients cl
    JOIN phones p ON cl.client_id = p.client_id
    JOIN calls c ON p.phone_number = c.phone_number
    JOIN tariffs t ON c.tariff_id = t.tariff_id
    GROUP BY cl.last_name
    """
    data, headers = execute_read_query(conn, q6)
    print_table("Хвилини за типами (Перехресний запит)", data, headers)

    conn.close()

if __name__ == "__main__":
    main()