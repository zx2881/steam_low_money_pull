import pymysql
import os
# 数据库连接配置：把密码改成你本机 MySQL 的密码即可
DB = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': os.environ.get('zuoye_sql_password'),
    'database': 'steam_tracker',
    'charset': 'utf8mb4',
}


def batch_import_prices(file_path):
    conn = pymysql.connect(**DB)
    cursor = conn.cursor()

    # 1. 读文件，把每一行拆成一条元组
    records = []
    try:
        with open(file_path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split(',')
                records.append((int(parts[0]), float(parts[1]), int(parts[2]), parts[3]))
    except FileNotFoundError:
        print(f"找不到数据文件：{file_path}")
        return

    # 2. 参数化批量插入：%s 是占位符，由 pymysql 负责转义，不做字符串拼接
    sql = """
    INSERT INTO price_history (game_id, current_price, discount_rate, recorded_at)
    VALUES (%s, %s, %s, %s)
    """
    # pi-lens-ignore: python-sql-injection -- 参数已用 %s 占位符绑定
    cursor.executemany(sql, records)
    conn.commit()
    print(f"成功批量入库 {len(records)} 条价格波动记录！")

    # 3. 顺便打印表里现在一共多少条，方便和导入前对比
    cursor.execute("SELECT COUNT(*) FROM price_history")
    total = cursor.fetchone()
    if total:
        print(f"price_history 表现有 {total[0]} 条记录。")

    cursor.close()
    conn.close()


if __name__ == '__main__':
    batch_import_prices('steam_prices.txt')