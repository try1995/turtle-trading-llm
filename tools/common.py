"""Shared infrastructure helpers used by data-source modules and delivery."""
import os
import requests
from loguru import logger
from markitdown import MarkItDown
from readability import Document
from bs4 import BeautifulSoup
import pymupdf


def markdownpdf(file_path: str) -> str:
    """Convert a PDF to text using MarkItDown, falling back to PyMuPDF."""
    result = ""
    try:
        md = MarkItDown(docintel_endpoint="<document_intelligence_endpoint>")
        result = md.convert(file_path).text_content
    except Exception as e:
        logger.error(e)
    if not result:
        try:
            doc = pymupdf.open(file_path)
            for page in doc:
                result += page.get_text()
            return result
        except Exception as e:
            logger.error(e)
    return result or "未抽取到结果"


def fetch_url_content(url: str) -> str:
    """Fetch a URL and return the readable main text."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
    }
    html = requests.get(url, headers=headers, timeout=10).text
    doc = Document(html)
    main_html = doc.summary(html_partial=True)
    soup = BeautifulSoup(main_html, "html.parser")
    return soup.get_text(separator="\n", strip=True)


def get_market(code: str) -> str:
    """Return 'sh' / 'sz' / 'bj' for an A-share code."""
    code = code.strip()
    if code.startswith(("6", "9")):
        return "sh"
    if code.startswith(("0", "3")):
        return "sz"
    return "bj"


def get_a_symbol_info(symbol: str):
    """Look up an A-share symbol in the database."""
    from .sql_utils import select, AStockInfos, find_record

    smt = select(AStockInfos).where(AStockInfos.symbol == symbol)
    records = find_record(smt)
    if records:
        res: AStockInfos = records[0]["AStockInfos"]
        return res.name, res.symbol, res.jys
    return None


def find_symbol_by_name(name: str) -> list[tuple[str, str]]:
    """Fuzzy-match A-share names, returning ``[(symbol, name), ...]``."""
    from .sql_utils import select, AStockInfos, find_record

    smt = select(AStockInfos).where(AStockInfos.name.contains(name)).limit(5)
    records = find_record(smt)
    return [(r["AStockInfos"].symbol, r["AStockInfos"].name or "") for r in records]


@logger.catch(reraise=True)
def push_server_jio(title: str, desp: str) -> bool:
    """Send a Server酱 notification. Returns False when not configured/failed."""
    sendkey = os.environ.get("SERVER_JIO_KEY", "")
    if not sendkey:
        return False
    push_url = f"https://sctapi.ftqq.com/{sendkey}.send"
    ret = requests.post(push_url, data={"title": title, "desp": desp})
    logger.debug(ret.content)
    try:
        return ret.json().get("code") == 0
    except Exception:
        return False


def get_env_vars(prefix: str = "tenant_") -> dict:
    """Return environment variables starting with *prefix*."""
    return {k: v for k, v in os.environ.items() if k.startswith(prefix)}
