"""SEC Form 4 (insider transaction) XML parser.

Backs project #4 (Insider Trading Tracker). Form 4 documents are XML with a
stable schema. We parse the non-derivative transaction table, which holds the
open-market buys and sells people care about.

Relevant structure (SEC ownershipDocument schema):
  <ownershipDocument>
    <issuer><issuerCik>..</issuerCik></issuer>
    <reportingOwner>
      <reportingOwnerId><rptOwnerName>..</rptOwnerName></reportingOwnerId>
      <reportingOwnerRelationship><officerTitle>..</officerTitle>...</...>
    </reportingOwner>
    <nonDerivativeTable>
      <nonDerivativeTransaction>
        <transactionDate><value>YYYY-MM-DD</value></transactionDate>
        <transactionCoding><transactionCode>P</transactionCode></transactionCoding>
        <transactionAmounts>
          <transactionShares><value>..</value></transactionShares>
          <transactionPricePerShare><value>..</value></transactionPricePerShare>
        </transactionAmounts>
      </nonDerivativeTransaction>
    </nonDerivativeTable>
  </ownershipDocument>

Transaction codes: 'P' = open-market purchase, 'S' = open-market sale, 'A' =
grant/award, 'M' = option exercise, 'F' = tax withholding, etc. The screener
typically filters to P/S for genuine sentiment signal.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime

from app.adapters.base import InsiderTxn


def _text(node: ET.Element | None, path: str) -> str | None:
    if node is None:
        return None
    el = node.find(path)
    return el.text.strip() if el is not None and el.text else None


def parse_form4(xml_text: str, accession_no: str) -> list[InsiderTxn]:
    """Parse a Form 4 XML document into a list of non-derivative transactions.

    Raises ET.ParseError on malformed XML (never returns fabricated rows).
    Derivative transactions (options grants etc.) are intentionally skipped;
    the tracker focuses on direct share buys/sells.
    """
    root = ET.fromstring(xml_text)

    owner = root.find("reportingOwner")
    name = _text(owner, "reportingOwnerId/rptOwnerName") or "Unknown"
    title = _text(owner, "reportingOwnerRelationship/officerTitle")

    txns: list[InsiderTxn] = []
    table = root.find("nonDerivativeTable")
    if table is None:
        return txns

    for t in table.findall("nonDerivativeTransaction"):
        date_str = _text(t, "transactionDate/value")
        code = _text(t, "transactionCoding/transactionCode")
        shares_str = _text(t, "transactionAmounts/transactionShares/value")
        price_str = _text(t, "transactionAmounts/transactionPricePerShare/value")

        if not (date_str and code and shares_str):
            # Incomplete row — skip rather than guess.
            continue

        txns.append(InsiderTxn(
            insider_name=name,
            insider_title=title,
            transaction_date=datetime.strptime(date_str, "%Y-%m-%d").date(),
            code=code,
            shares=float(shares_str),
            price=float(price_str) if price_str else None,
            accession_no=accession_no,
        ))
    return txns


def net_insider_activity(txns: list[InsiderTxn]) -> dict:
    """Summarize buys vs sells for a sentiment readout.

    Only P (purchase) and S (sale) count as market sentiment; grants and
    tax-withholding events are excluded because they aren't discretionary trades.
    """
    bought = sum(t.shares for t in txns if t.code == "P")
    sold = sum(t.shares for t in txns if t.code == "S")
    return {
        "shares_bought": bought,
        "shares_sold": sold,
        "net_shares": bought - sold,
        "buy_transactions": sum(1 for t in txns if t.code == "P"),
        "sell_transactions": sum(1 for t in txns if t.code == "S"),
    }
