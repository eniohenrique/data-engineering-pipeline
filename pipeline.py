"""Pipeline de ingestão de pedidos sintéticos em SQLite."""
import argparse
import csv
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
import logging
from pathlib import Path
import sqlite3
from contextlib import closing
from uuid import uuid4

COLUMNS = {'order_id', 'order_date', 'region', 'amount_cents'}
SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    order_date TEXT NOT NULL,
    region TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK(amount_cents >= 0)
);
CREATE TABLE IF NOT EXISTS rejected (
    source_hash TEXT NOT NULL, line_no INTEGER NOT NULL,
    reason TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(source_hash, line_no)
);
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY, source_hash TEXT NOT NULL,
    inserted INTEGER NOT NULL, duplicate INTEGER NOT NULL,
    rejected INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

@dataclass
class Metrics:
    inserted: int = 0
    duplicate: int = 0
    rejected: int = 0


def transform(row):
    """Normaliza os valores e rejeita registros incoerentes."""
    if None in row or any(row.get(c) is None for c in COLUMNS):
        raise ValueError('colunas ausentes ou excedentes')
    key = row['order_id'].strip()
    region = row['region'].strip().upper()
    if not key or region not in {'N', 'NE', 'CO', 'SE', 'S'}:
        raise ValueError('identificador ou região inválida')
    day = date.fromisoformat(row['order_date'].strip()).isoformat()
    amount = int(row['amount_cents'])
    if not 0 <= amount <= 10**12:
        raise ValueError('valor fora do limite aceito')
    return (key, day, region, amount)


def process(source, database):
    """Executa a carga e registra resultados em uma transação."""
    source = Path(source)
    content = source.read_bytes()
    source_hash = sha256(content).hexdigest()
    import io
    reader = csv.DictReader(io.StringIO(content.decode('utf-8-sig'), newline=''))
    if set(reader.fieldnames or []) != COLUMNS or len(reader.fieldnames or []) != len(COLUMNS):
        raise ValueError('cabeçalho CSV inválido')
    metrics = Metrics()
    run_id = str(uuid4())
    with closing(sqlite3.connect(database)) as db:
        db.executescript(SCHEMA)
        with db:
            for row in reader:
                try:
                    values = transform(row)
                    existing = db.execute(
                        'SELECT order_id,order_date,region,amount_cents FROM orders WHERE order_id=?',
                        (values[0],)
                    ).fetchone()
                    if existing == values:
                        metrics.duplicate += 1
                    elif existing:
                        raise ValueError('identificador existente com dados diferentes')
                    else:
                        db.execute('INSERT INTO orders VALUES (?,?,?,?)', values)
                        metrics.inserted += 1
                except (ValueError, TypeError) as error:
                    # Quarentena idempotente para o mesmo arquivo e linha.
                    db.execute('INSERT OR IGNORE INTO rejected VALUES (?,?,?,?)',
                               (source_hash, reader.line_num, str(error), json.dumps(row, ensure_ascii=False)))
                    metrics.rejected += 1
            db.execute('INSERT INTO runs(run_id,source_hash,inserted,duplicate,rejected) VALUES (?,?,?,?,?)',
                       (run_id, source_hash, metrics.inserted, metrics.duplicate, metrics.rejected))
    logging.info('run_id=%s inserted=%d duplicate=%d rejected=%d', run_id,
                 metrics.inserted, metrics.duplicate, metrics.rejected)
    return metrics


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input', default='data/orders.csv')
    cli.add_argument('--db', default='output/pipeline.db')
    args = cli.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    try:
        print(json.dumps(vars(process(args.input, args.db)), ensure_ascii=False))
    except (OSError, ValueError, sqlite3.Error, csv.Error) as error:
        logging.error('Falha no pipeline: %s', error)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
