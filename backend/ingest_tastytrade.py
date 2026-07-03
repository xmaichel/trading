"""Ingestión de CSV de Tastytrade — positions, transactions_history, year_to_date_history."""

import csv
import os
import shutil
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path


# Directorio base donde dejas los CSV
SOURCE_DIR = Path("/root/obsidian-vault/002-FINANZAS/Trading/positions")
# Directorio donde se mueven los archivos procesados
PROCESSED_DIR = SOURCE_DIR / "processed"


def ensure_processed_dir():
    """Crea el directorio processed si no existe."""
    PROCESSED_DIR.mkdir(exist_ok=True)


def find_latest_csv(pattern: str) -> Optional[Path]:
    """Encuentra el CSV más reciente que coincida con el patrón."""
    files = list(SOURCE_DIR.glob(pattern))
    if not files:
        return None
    # Ordenar por fecha de modificación (más reciente primero)
    files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    return files[0]


def read_positions_csv(filepath: Path) -> List[Dict]:
    """Lee el CSV de positions y retorna lista de dicts normalizados."""
    positions = []
    with open(filepath, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Normalizar campos esperados (Tastytrade export)
            ticker = row.get('Symbol', '').strip().upper()
            if not ticker:
                continue
            # Filtrar opciones (tienen espacio o formato especial)
            if ' ' in ticker or 'P' in ticker[-5:] or 'C' in ticker[-5:]:
                continue
            try:
                qty = float(row.get('Quantity', 0) or 0)
                total_cost = float(row.get('Cost', 0) or 0)
                # Calcular entry price = |cost| / qty (Tastytrade exporta cost como negativo)
                entry = abs(total_cost) / qty if qty > 0 else 0
                # El CSV puede tener 'Current Price' o similar
                current_price = row.get('Current Price', '').strip()
                current_price = float(current_price) if current_price else None
            except ValueError:
                continue
            
            positions.append({
                "ticker": ticker,
                "qty": qty,
                "entry": round(entry, 2),
                "current_price": current_price,
                "type": row.get('Type', 'EQUITY'),
            })
    return positions


def read_transactions_csv(filepath: Path) -> List[Dict]:
    """Lee el CSV de transactions_history."""
    transactions = []
    with open(filepath, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ticker = row.get('Symbol', '').strip().upper()
            if not ticker:
                continue
            transactions.append({
                "ticker": ticker,
                "date": row.get('Date', '').strip(),
                "action": row.get('Action', '').strip(),
                "quantity": float(row.get('Quantity', 0) or 0),
                "price": float(row.get('Price', 0) or 0),
                "amount": float(row.get('Amount', 0) or 0),
            })
    return transactions


def read_ytd_csv(filepath: Path) -> List[Dict]:
    """Lee el CSV de year_to_date_history."""
    ytd = []
    with open(filepath, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ticker = row.get('Symbol', '').strip().upper()
            if not ticker:
                continue
            ytd.append({
                "ticker": ticker,
                "date": row.get('Date', '').strip(),
                "action": row.get('Action', '').strip(),
                "quantity": float(row.get('Quantity', 0) or 0),
                "price": float(row.get('Price', 0) or 0),
                "amount": float(row.get('Amount', 0) or 0),
            })
    return ytd


def move_to_processed(filepath: Path) -> Path:
    """Mueve el archivo a la carpeta processed con timestamp."""
    ensure_processed_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_name = f"{filepath.stem}_{timestamp}{filepath.suffix}"
    dest = PROCESSED_DIR / new_name
    shutil.move(str(filepath), str(dest))
    return dest


def ingest_all() -> Dict:
    """Procesa los 3 archivos CSV más recientes y los marca como procesados."""
    results = {
        "positions": {"processed": False, "count": 0, "file": None},
        "transactions_history": {"processed": False, "count": 0, "file": None},
        "year_to_date_history": {"processed": False, "count": 0, "file": None},
        "timestamp": datetime.now().isoformat(),
    }
    
    # 1. Positions
    pos_file = find_latest_csv("tastytrade_positions_*.csv")
    if pos_file:
        positions = read_positions_csv(pos_file)
        results["positions"] = {
            "processed": True,
            "count": len(positions),
            "file": pos_file.name,
            "data": positions,
        }
        move_to_processed(pos_file)
    
    # 2. Transactions History
    tx_file = find_latest_csv("tastytrade_transactions_history_*.csv")
    if tx_file:
        transactions = read_transactions_csv(tx_file)
        results["transactions_history"] = {
            "processed": True,
            "count": len(transactions),
            "file": tx_file.name,
            "data": transactions,
        }
        move_to_processed(tx_file)
    
    # 3. Year to Date History
    ytd_file = find_latest_csv("tastytrade_year_to_date_history_*.csv")
    if ytd_file:
        ytd = read_ytd_csv(ytd_file)
        results["year_to_date_history"] = {
            "processed": True,
            "count": len(ytd),
            "file": ytd_file.name,
            "data": ytd,
        }
        move_to_processed(ytd_file)
    
    return results


def get_latest_positions() -> List[Dict]:
    """Obtiene las posiciones más recientes (desde processed o source)."""
    # Primero busca en processed
    files = list(PROCESSED_DIR.glob("tastytrade_positions_*.csv"))
    if not files:
        files = list(SOURCE_DIR.glob("tastytrade_positions_*.csv"))
    
    if not files:
        return []
    
    files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    return read_positions_csv(files[0])


if __name__ == "__main__":
    # Test rápido
    result = ingest_all()
    print(f"Ingestión completada: {result}")