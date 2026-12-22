
from pathlib import Path
from typing import TypedDict

import httpx
from fastmcp import FastMCP

mcp = FastMCP("finbank-mcp")

BASE_URL = "http://localhost:8080"
POLICY_FILE = Path(__file__).parent / "policies" / "bonifici.md"


class BalanceInfo(TypedDict):
    account_id: int
    balance: float
    currency: str


class TransferResult(TypedDict):
    status: str
    message: str


@mcp.tool()
def get_balance(id: int) -> BalanceInfo:
    """
    Recupera il saldo aggiornato di un conto LipariBank.
    Usa questo strumento ogni volta che l'utente chiede
    il saldo di un conto.

    Args:
        id: Identificativo numerico del conto.
    """
    try:
        response = httpx.get(
            f"{BASE_URL}/api/accounts/{id}",
            timeout=10
        )
        response.raise_for_status()
        data = response.json()

        return {
            "account_id": data["id"],
            "balance": data["balance"],
            "currency": data["currency"]
        }

    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise RuntimeError(
            f"Impossibile recuperare il saldo del conto {id}"
        ) from exc


@mcp.tool()
def execute_transfer(
    source: int,
    target: int,
    amount: float,
    authorization_token: str
) -> dict:
    """
    Esegue un bonifico reale tra due conti.

    ATTENZIONE: operazione finanziaria con effetti reali.

    Richiede un token di autorizzazione rilasciato
    e verificato dal backend dopo l'approvazione umana.

    Non utilizzare token inventati o non autorizzati.

    Args:
        source: ID del conto di origine.
        target: ID del conto destinatario.
        amount: Importo da trasferire.
        authorization_token: Token di autorizzazione verificabile dal backend.
    """
    if source == target:
        raise ValueError("I conti devono essere differenti.")

    if amount <= 0:
        raise ValueError("L'importo deve essere positivo.")

    if not authorization_token:
        raise ValueError("Autorizzazione obbligatoria.")

    try:
        response = httpx.post(
            f"{BASE_URL}/api/movements/transfer",
            json={
                "sourceAccountId": source,
                "targetAccountId": target,
                "amount": amount
            },
            headers={
                "Authorization": f"Bearer {authorization_token}"
            },
            timeout=10
        )
        response.raise_for_status()
        return response.json()

    except httpx.HTTPError as exc:
        raise RuntimeError(
            "Bonifico non completato: errore del backend."
        ) from exc


@mcp.resource("liparibank://policies/bonifici")
def transfer_policy() -> str:
    """Policy aziendale relativa ai bonifici."""
    if not POLICY_FILE.is_file():
        raise RuntimeError("Documento di policy non disponibile.")

    return POLICY_FILE.read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
