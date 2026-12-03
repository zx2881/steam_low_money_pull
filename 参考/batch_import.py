import pymysql

def batch_import_prices(file_path):
    conn = pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='',  # 替换为你的MySQL密码
        database='steam_tracker',
        charset='utf8mb4'
    )
    cursor = conn.cursor()

    records = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(',')
            records.append((int(parts[0]), float(parts[1]), int(parts[2]), parts[3]))

    sql = """
    INSERT INTO price_history (game_id, current_price, discount_rate, recorded_at)
    VALUES (%s, %s, %s, %s)
    """
    
    count = 0
    for record in records:
        cursor.execute(sql, record)  # 每次传入一条元组，调用你们学过的 execute()
        count += 1

    conn.commit()
    print(f"成功批量入库 {count} 条价格波动记录！")

    cursor.close()
    conn.close()

if __name__ == '__main__':
    batch_import_prices('steam_prices.txt')