import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker, scoped_session

# app.pyと同じディレクトリにある.envを読み込む
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# DB接続
if os.environ.get("RUNNING_IN_DOCKER") == 'true':
    db_host = os.environ["DB_HOST"]
else:
    db_host = 'localhost'

database_url = URL.create(
    "mysql+pymysql",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=db_host,
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
    query={"charset": "utf8mb4"}
)

engine = create_engine(
    database_url, 
    echo=os.environ.get("SQL_ECHO") == "1",
    pool_pre_ping=True,
)

Session = scoped_session(sessionmaker(bind=engine))
