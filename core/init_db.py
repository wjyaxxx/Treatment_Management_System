from db import DB_NAME, SQL_SERVER, init_schema_and_seed


if __name__ == "__main__":
    init_schema_and_seed()
    print(f"SQL Server 测试数据库已初始化：server={SQL_SERVER}, database={DB_NAME}")
