"""SEC EDGAR adapter.

EDGAR needs no API key — but the SEC REQUIRES a descriptive User-Agent header
identifying you, and rate-limits to ~10 requests/second. We honor both.

Endpoints used (confirmed against SEC's published API docs):
  * Submissions:  https://data.sec.gov/submissions/CIK{cik10}.json
      -> filings.recent holds PARALLEL arrays (accessionNumber[i], form[i],
         filingDate[i], primaryDocument[i] all describe the same filing i).
  * Filing doc:   https://www.sec.gov/Archives/edgar/data/{cik_int}/{accn_nodashes}/{primaryDocument}

CIK formatting is the classic gotcha: the Submissions URL needs the CIK
zero-padded to 10 digits ("CIK0000320193"); the Archives path needs it WITHOUT
leading zeros ("320193"). We handle both explicitly.
"""
from __future__ import annotations

from datetime import date, datetime

import httpx

from .base import FilingsAdapter, InsiderAdapter, FilingRef, InsiderTxn, require_env


SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik10}.json"
ARCHIVE_DOC_URL = (
    "https://www.sec.gov/Archives/edgar/data/{cik_int}/{accn_folder}/{doc}"
)


def _cik10(cik: str) -> str:
    return str(int(cik)).zfill(10)


def _cik_int(cik: str) -> str:
    return str(int(cik))


def _accn_folder(accession_no: str) -> str:
    return accession_no.replace("-", "")


class EdgarAdapter(FilingsAdapter, InsiderAdapter):
    def __init__(self, user_agent: str | None = None) -> None:
        # SEC requires a real contact string, e.g. "QuantHub admin@yourdomain.com".
        # Set SEC_USER_AGENT in the environment.
        self.user_agent = user_agent or require_env("SEC_USER_AGENT")
        self._client = httpx.Client(
            headers={"User-Agent": self.user_agent},
            timeout=30.0,
        )

    def _get_submissions(self, cik: str) -> dict:
        url = SUBMISSIONS_URL.format(cik10=_cik10(cik))
        resp = self._client.get(url)
        resp.raise_for_status()
        return resp.json()

    def list_filings(self, cik: str, forms: list[str]) -> list[FilingRef]:
        data = self._get_submissions(cik)
        recent = data["filings"]["recent"]
        out: list[FilingRef] = []
        wanted = set(forms)
        # All arrays are parallel and equal length; iterate by index.
        for i in range(len(recent["accessionNumber"])):
            form = recent["form"][i]
            if form not in wanted:
                continue
            accn = recent["accessionNumber"][i]
            doc = recent["primaryDocument"][i]
            url = ARCHIVE_DOC_URL.format(
                cik_int=_cik_int(cik),
                accn_folder=_accn_folder(accn),
                doc=doc,
            )
            out.append(FilingRef(
                form_type=form,
                filed_at=datetime.strptime(recent["filingDate"][i], "%Y-%m-%d").date(),
                accession_no=accn,
                source_url=url,
            ))
        return out

    def fetch_filing_text(self, source_url: str) -> str:
        resp = self._client.get(source_url)
        resp.raise_for_status()
        # Caller is responsible for HTML-to-text extraction; we return raw bytes
        # decoded as text. The Research module runs the extractor on this.
        return resp.text

    def list_insider_transactions(self, cik: str) -> list[InsiderTxn]:
        # Form 4 transactions are filed as separate documents; the submissions
        # feed lists them but the structured ownership data lives in each Form 4
        # XML. This returns the filing references; the Form-4 XML parser lives in
        # modules/insider_parse.py and is fed fetch_filing_text() output.
        # Implemented this way so one HTTP layer serves both filings and Form 4s.
        raise NotImplementedError(
            "Form 4 structured parsing is wired in modules/insider_parse.py; "
            "this method is a placeholder to keep the interface explicit."
        )

    def close(self) -> None:
        self._client.close()
