"""Verify Form 4 XML parsing against a representative SEC ownershipDocument."""
import sys
from datetime import date
sys.path.insert(0, "/home/claude/quanthub/services/analytics")

from app.modules.insider_parse import parse_form4, net_insider_activity

# Representative Form 4 XML matching SEC's ownershipDocument schema.
SAMPLE = """<?xml version="1.0"?>
<ownershipDocument>
  <issuer><issuerCik>0000320193</issuerCik><issuerTradingSymbol>AAPL</issuerTradingSymbol></issuer>
  <reportingOwner>
    <reportingOwnerId><rptOwnerName>COOK TIMOTHY D</rptOwnerName></reportingOwnerId>
    <reportingOwnerRelationship><isOfficer>1</isOfficer><officerTitle>CEO</officerTitle></reportingOwnerRelationship>
  </reportingOwner>
  <nonDerivativeTable>
    <nonDerivativeTransaction>
      <transactionDate><value>2025-04-15</value></transactionDate>
      <transactionCoding><transactionCode>S</transactionCode></transactionCoding>
      <transactionAmounts>
        <transactionShares><value>50000</value></transactionShares>
        <transactionPricePerShare><value>198.42</value></transactionPricePerShare>
      </transactionAmounts>
    </nonDerivativeTransaction>
    <nonDerivativeTransaction>
      <transactionDate><value>2025-04-16</value></transactionDate>
      <transactionCoding><transactionCode>P</transactionCode></transactionCoding>
      <transactionAmounts>
        <transactionShares><value>10000</value></transactionShares>
        <transactionPricePerShare><value>199.10</value></transactionPricePerShare>
      </transactionAmounts>
    </nonDerivativeTransaction>
  </nonDerivativeTable>
</ownershipDocument>"""


def test_parse_form4():
    txns = parse_form4(SAMPLE, accession_no="0000320193-25-000123")
    assert len(txns) == 2
    sale = txns[0]
    assert sale.insider_name == "COOK TIMOTHY D"
    assert sale.insider_title == "CEO"
    assert sale.transaction_date == date(2025, 4, 15)
    assert sale.code == "S"
    assert sale.shares == 50000.0
    assert sale.price == 198.42
    assert sale.accession_no == "0000320193-25-000123"
    print("PASS Form 4 parses name, title, date, code, shares, price")


def test_net_activity():
    txns = parse_form4(SAMPLE, "x")
    summary = net_insider_activity(txns)
    assert summary["shares_bought"] == 10000
    assert summary["shares_sold"] == 50000
    assert summary["net_shares"] == -40000   # net selling
    assert summary["buy_transactions"] == 1
    assert summary["sell_transactions"] == 1
    print("PASS net insider activity (net -40,000 shares, i.e. net selling)")


def test_malformed_raises():
    import xml.etree.ElementTree as ET
    try:
        parse_form4("<not valid xml", "x")
    except ET.ParseError:
        print("PASS malformed XML raises (never fabricates rows)")
        return
    raise AssertionError("should have raised on malformed XML")


if __name__ == "__main__":
    test_parse_form4()
    test_net_activity()
    test_malformed_raises()
    print("\nAll Form 4 parser tests passed.")
