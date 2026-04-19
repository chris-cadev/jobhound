import os
from typing import Dict, List

from dotenv import load_dotenv
from notion_client import Client
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

load_dotenv()


notion_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception(lambda e: True),
    reraise=True
)


def get_notion_client() -> Client:
    api_key = os.getenv("NOTION_API_KEY")
    if not api_key:
        raise ValueError("Missing NOTION_API_KEY in environment")
    return Client(auth=api_key)


@notion_retry
def get_notion_schema(database_id: str) -> Dict:
    notion = get_notion_client()
    db = notion.databases.retrieve(database_id=database_id)
    data_sources = db.get("data_sources", [])

    if not data_sources:
        raise ValueError("No data_sources found in database")

    data_source_id = data_sources[0]["id"]
    ds = notion.data_sources.retrieve(data_source_id=data_source_id)
    return ds["properties"]


@notion_retry
def fetch_all_pages(database_id: str) -> List[Dict]:
    notion = get_notion_client()
    db = notion.databases.retrieve(database_id=database_id)
    data_sources = db.get("data_sources", [])

    if not data_sources:
        raise ValueError("No data_sources found")

    data_source_id = data_sources[0]["id"]

    pages = []
    cursor = None

    while True:
        response = notion.data_sources.query(
            data_source_id=data_source_id,
            start_cursor=cursor
        )
        pages.extend(response["results"])

        if not response.get("has_more"):
            break
        cursor = response.get("next_cursor")

    pages = [p for p in pages if not p.get("in_trash", False)]
    return pages


def map_notion_type(notion_type: str) -> str:
    return {
        "title": "TEXT",
        "rich_text": "TEXT",
        "number": "REAL",
        "select": "TEXT",
        "status": "TEXT",
        "multi_select": "TEXT",
        "date": "TEXT",
        "checkbox": "INTEGER",
        "url": "TEXT",
        "email": "TEXT",
        "phone_number": "TEXT",
        "people": "TEXT",
        "files": "TEXT",
        "relation": "TEXT",
        "rollup": "TEXT",
        "formula": "TEXT",
        "created_time": "TEXT",
        "last_edited_time": "TEXT",
    }.get(notion_type, "TEXT")


def normalize_column(name: str) -> str:
    return (
        name.strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace(".", "_")
    )


def quote_identifier(identifier: str) -> str:
    return f'"{identifier}"'


def extract_value(prop: Dict):
    if not prop:
        return None

    t = prop["type"]

    if t == "title":
        return prop[t][0]["plain_text"] if prop[t] else None
    if t == "rich_text":
        return prop[t][0]["plain_text"] if prop[t] else None
    if t == "number":
        return prop[t]
    if t in ["select", "status"]:
        return prop[t]["name"] if prop[t] else None
    if t == "multi_select":
        return ",".join([x["name"] for x in prop[t]])
    if t == "date":
        return prop[t]["start"] if prop[t] else None
    if t == "checkbox":
        return int(prop[t])
    if t in ["url", "email", "phone_number"]:
        return prop[t]
    if t == "people":
        return ",".join([p["id"] for p in prop[t]])
    if t == "relation":
        return ",".join([r["id"] for r in prop[t]])
    if t == "formula":
        return str(prop[t].get(prop[t]["type"]))

    return None


def build_create_table_sql(table_name: str, schema: Dict) -> str:
    columns = ['"id" TEXT PRIMARY KEY']

    for name, prop in schema.items():
        col = normalize_column(name)
        col_type = map_notion_type(prop["type"])
        columns.append(f'{quote_identifier(col)} {col_type}')

    return f"""
    CREATE TABLE IF NOT EXISTS {quote_identifier(table_name)} (
        {", ".join(columns)}
    );
    """


def sync_schema(table_name: str, schema: Dict, conn):
    cursor = conn.cursor()
    cursor.execute(build_create_table_sql(table_name, schema))

    cursor.execute(f'PRAGMA table_info({quote_identifier(table_name)})')
    existing_cols = {row[1] for row in cursor.fetchall()}

    for name, prop in schema.items():
        col = normalize_column(name)
        if col not in existing_cols:
            col_type = map_notion_type(prop["type"])
            print(f"[Schema] Adding column: {col}")
            cursor.execute(f"""
                ALTER TABLE {quote_identifier(table_name)}
                ADD COLUMN {quote_identifier(col)} {col_type}
            """)


def upsert_rows(table_name: str, schema: Dict, pages: List[Dict], conn):
    cursor = conn.cursor()

    columns = ["id"] + [normalize_column(name) for name in schema.keys()]
    col_sql = ", ".join([quote_identifier(c) for c in columns])
    placeholders = ", ".join(["?"] * len(columns))

    update_clause = ", ".join(
        f"{quote_identifier(c)}=excluded.{quote_identifier(c)}"
        for c in columns[1:]
    )

    sql = f"""
    INSERT INTO {quote_identifier(table_name)} ({col_sql})
    VALUES ({placeholders})
    ON CONFLICT(id) DO UPDATE SET
    {update_clause}
    """

    for page in pages:
        row = [page["id"]]
        props = page["properties"]
        for name in schema.keys():
            row.append(extract_value(props.get(name)))
        cursor.execute(sql, row)


def delete_missing_rows(table_name: str, pages: List[Dict], conn):
    notion_ids = {p["id"] for p in pages}
    cursor = conn.cursor()

    cursor.execute(f"SELECT id FROM {quote_identifier(table_name)}")
    db_ids = {row[0] for row in cursor.fetchall()}

    to_delete = db_ids - notion_ids

    for _id in to_delete:
        cursor.execute(
            f"DELETE FROM {quote_identifier(table_name)} WHERE id = ?",
            (_id,)
        )

    if to_delete:
        print(f"[Sync] Deleted {len(to_delete)} rows")


def sync_from_notion(table_name: str = "notion_data"):
    database_id = os.getenv("NOTION_DB_ID")
    if not database_id:
        raise ValueError("Missing NOTION_DB_ID in environment")

    print("[Sync] Starting...")

    schema = get_notion_schema(database_id)
    pages = fetch_all_pages(database_id)

    from jobhound.repositories.sqlite_repo import DatabaseConnectionFactory

    factory = DatabaseConnectionFactory()
    with factory.create() as conn:
        sync_schema(table_name, schema, conn)
        upsert_rows(table_name, schema, pages, conn)
        delete_missing_rows(table_name, pages, conn)
        conn.commit()

    print("[Sync] Done.")