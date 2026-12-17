"""tawjih research: looking things up outside this computer, with sources.

    research web QUERY       the web: Wikipedia (no key), SearXNG, Brave,
                             Tavily or Exa (with their address or key)
        --chain a,b,c        the engines to try, in order (the policy's
                             search_chain, when set, is the most allowed)
        --on-fail stop|next|local   on a failure: stop (the default), the
                             next engine of the chain (said), or this
                             computer's files and books only
        --merge              ask every engine of the chain; one address
                             found twice is shown once, with both engines
        --full               each result's page, fetched by Tawjih itself
        --extract jina       ... through r.jina.ai instead (a third party;
                             only when asked, and recorded)
    research papers QUERY    arXiv, Crossref and OpenAlex (no key)
    research fetch URL       one page, as text
    research cite DOI        a reference for a DOI (Crossref)
    research list / show ID  what was looked up, by whom, from where

Three rules hold for every one:

- **Explicit permission.** The project's policy must say allow_web: true
  (`tawjih policy set --allow-web true --yes`), and allow_network must be true.
  The default is false.
- **Sources recorded.** Every lookup is kept in history/research/ (what was
  asked, the addresses of what came back, who asked, when), and
  `tawjih report history` lists it.
- **No private files sent.** What leaves is checked first: a query or a
  URL that carries text of a file tagged private (five words or more in a
  row), its id or its long title, is refused before anything is sent.

Every result is unverified: a page or a snippet is not evidence until a
person raises it with a source (tawjih card evidence).

Results are only shown, never written to a file; --save REF stages them
for REF's reading side, which a person applies with tawjih stage --apply.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import contextlib
import html
import html.parser
import io
import ipaddress
import json
import os
import re
import secrets
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from .core import Store, __version__, die
from .providers import POLICY_FILE, load_policy
from .outputs import search_ranked
from .commands import stage_change
from .router import PRIVATE_TAGS
from .tasks import actor

RESEARCH_SCHEMA = "tawjih.research.v1"
UA = "tawjih/%s (+https://github.com/AlmodinyMk/LLM-tawjih-Model-building)" \
    % __version__
TIMEOUT = 20
MIN_PIECE = 24
URLS = {  # each can be moved with TAWJIH_<NAME>_URL (a mirror, or a test)
    "wikipedia": "https://{lang}.wikipedia.org/w/api.php",
    "arxiv": "https://export.arxiv.org/api/query",
    "crossref": "https://api.crossref.org/works",
    "openalex": "https://api.openalex.org/works",
    "brave": "https://api.search.brave.com/res/v1/web/search",
    "tavily": "https://api.tavily.com/search",
    "exa": "https://api.exa.ai/search",
    "jina": "https://r.jina.ai/",
}
SEARCH_ENGINES = ("wikipedia", "searxng", "brave", "tavily", "exa")
ON_FAIL = ("stop", "next", "local")


def url_of(name, **kv):
    return os.environ.get("TAWJIH_%s_URL" % name.upper(),
                          URLS[name]).format(**kv)


# ------------------------------------------------------------ permission
def require_web(root):
    pol = load_policy(root)
    if pol.get("allow_web") is not True:
        die("the project's policy (%s) does not allow looking things up "
            "outside this computer; a person allows it with: tawjih policy "
            "set --allow-web true --yes" % POLICY_FILE)
    if pol["allow_network"] is not True:
        die("the project's policy (%s) has allow_network %s: nothing may "
            "leave this computer" % (POLICY_FILE,
                                     json.dumps(pol["allow_network"])))


def _norm(text):
    return re.sub(r"\s+", " ", text or "").strip().casefold()


GRAM = 5          # words in a row that, found in what leaves, are a leak


def _words(text):
    return re.findall(r"\w+", _norm(text))


def _grams(words):
    return {" ".join(words[i:i + GRAM])
            for i in range(max(0, len(words) - GRAM + 1))}


def private_pieces(st):
    """(file number, set of 5-word runs, ids and long titles) of every file
    tagged private."""
    out = []
    for n in st.nodes.values():
        if not {t.lower() for t in n.tags} & PRIVATE_TAGS:
            continue
        marks = {n.id.casefold()}
        if len(n.title) >= 12:
            marks.add(" ".join(_words(n.title)))
        grams = set()
        for side in ("human", "instructions", "code", "reading"):
            grams |= {g for g in _grams(_words(getattr(n, side, "") or ""))
                      if len(g) >= MIN_PIECE}
        out.append((st.number(n.id), marks, grams))
    return out


def private_leak(st, *texts):
    """The number of a private file whose text (five words or more in a
    row, of 24 characters or more), id or long title is in what would be
    sent, else None."""
    sent = _norm(" ".join(urllib.parse.unquote_plus(str(t)) for t in texts))
    if not sent:
        return None
    words = _words(sent)
    joined = " ".join(words)
    sent_grams = _grams(words)
    for num, marks, grams in private_pieces(st):
        for m in marks:
            if re.search(r"(?<!\w)%s(?!\w)" % re.escape(m), joined):
                return num
        if grams & sent_grams:
            return num
    return None


def guard(st, *texts):
    num = private_leak(st, *texts)
    if num:
        die("refused: what would be sent carries text of %s, a private "
            "file; nothing was sent" % num)


def _local_host(host):
    if os.environ.get("TAWJIH_RESEARCH_ALLOW_LOCAL") == "1":
        return False                          # tests, a local mirror
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False                          # the request will say so
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or \
                ip.is_reserved or ip.is_multicast:
            return True
    return False


def _own_searxng(url):
    """The person's own SearXNG (SEARXNG_URL: its host and port) may be on
    this computer."""
    own = urllib.parse.urlparse(os.environ.get("SEARXNG_URL") or "")
    u = urllib.parse.urlparse(url)
    return bool(own.hostname) and (u.hostname, u.port) == (own.hostname,
                                                         own.port)


def check_url(url):
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        die("research reaches http and https addresses only, not %s" % url)
    if _local_host(u.hostname) and not _own_searxng(url):
        die("%s is on this computer or its local network: research is for "
            "outside it" % u.hostname)


# ------------------------------------------------------------- requests
def get(url, params=None, headers=None, data=None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    check_url(url)
    h = {"User-Agent": UA, "Accept": "*/*"}
    h.update(headers or {})
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read(4 * 1024 * 1024)
            ctype = r.headers.get("Content-Type", "")
            final = r.geturl()
    except urllib.error.HTTPError as e:
        die("%s answered %s %s" % (urllib.parse.urlparse(url).hostname,
                                   e.code, e.reason))
    except (urllib.error.URLError, OSError) as e:
        die("could not reach %s (%s)" % (urllib.parse.urlparse(url).hostname,
                                        getattr(e, "reason", e)))
    m = re.search(r"charset=([\w-]+)", ctype)
    return raw.decode(m.group(1) if m else "utf-8", "replace"), ctype, final


def get_json(url, params=None, headers=None, data=None):
    text, _, _ = get(url, params, headers, data)
    try:
        return json.loads(text)
    except ValueError:
        die("%s did not answer JSON" % urllib.parse.urlparse(url).hostname)


class _Text(html.parser.HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header",
            "form", "aside"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6",
             "tr", "section", "article", "blockquote", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.title, self._in_title = [], 0, "", False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag == "title":
            self._in_title = True
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag == "title":
            self._in_title = False
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def html_text(text):
    p = _Text()
    p.feed(text)
    body = re.sub(r"[ \t\r\f\v]+", " ", "".join(p.out))
    body = re.sub(r"\n\s*\n+", "\n\n", body).strip()
    return p.title.strip(), body


# -------------------------------------------------------------- lookups
def fetch(url, limit=6000):
    text, ctype, final = get(url)
    if "html" in ctype or text.lstrip()[:15].lower().startswith(
            ("<!doctype", "<html")):
        title, body = html_text(text)
    else:
        title, body = "", text
    return {"title": title or final, "url": final,
            "text": body[:limit], "chars": len(body)}


def web(query, engine=None, top=5, lang="en"):
    engine = engine or os.environ.get("TAWJIH_SEARCH") or (
        "searxng" if os.environ.get("SEARXNG_URL") else
        "brave" if os.environ.get("BRAVE_API_KEY") else
        "tavily" if os.environ.get("TAVILY_API_KEY") else
        "exa" if os.environ.get("EXA_API_KEY") else "wikipedia")
    if engine == "wikipedia":
        d = get_json(url_of("wikipedia", lang=lang), {
            "action": "query", "list": "search", "srsearch": query,
            "srlimit": top, "format": "json", "utf8": 1})
        base = "https://%s.wikipedia.org/wiki/" % lang
        return engine, [{"title": r["title"],
                         "url": base + urllib.parse.quote(
                             r["title"].replace(" ", "_")),
                         "snippet": html.unescape(re.sub(
                             r"<[^>]+>", "", r.get("snippet", "")))}
                        for r in d.get("query", {}).get("search", [])]
    if engine == "searxng":
        base = os.environ.get("SEARXNG_URL")
        if not base:
            die("searxng needs SEARXNG_URL, the address of your instance")
        d = get_json(base.rstrip("/") + "/search",
                     {"q": query, "format": "json"})
        return engine, [{"title": r.get("title"), "url": r.get("url"),
                         "snippet": r.get("content", "")}
                        for r in d.get("results", [])[:top]]
    if engine == "brave":
        key = os.environ.get("BRAVE_API_KEY")
        if not key:
            die("brave needs BRAVE_API_KEY")
        d = get_json(url_of("brave"), {"q": query, "count": top},
                     {"X-Subscription-Token": key,
                      "Accept": "application/json"})
        return engine, [{"title": r.get("title"), "url": r.get("url"),
                         "snippet": re.sub(r"<[^>]+>", "",
                                           r.get("description", ""))}
                        for r in d.get("web", {}).get("results", [])[:top]]
    if engine == "tavily":
        key = os.environ.get("TAVILY_API_KEY")
        if not key:
            die("tavily needs TAVILY_API_KEY")
        d = get_json(url_of("tavily"), headers={
            "Authorization": "Bearer " + key},
            data={"query": query, "max_results": top})
        return engine, [{"title": r.get("title"), "url": r.get("url"),
                         "snippet": r.get("content", "")}
                        for r in d.get("results", [])[:top]]
    if engine == "exa":
        key = os.environ.get("EXA_API_KEY")
        if not key:
            die("exa needs EXA_API_KEY")
        d = get_json(url_of("exa"), headers={"x-api-key": key},
                     data={"query": query, "numResults": top})
        return engine, [{"title": r.get("title") or r.get("url"),
                         "url": r.get("url"),
                         "snippet": (r.get("text") or " ".join(
                             r.get("highlights") or []))[:400]}
                        for r in d.get("results", [])[:top]]
    die("engine is one of: " + ", ".join(SEARCH_ENGINES))
    return engine, []


def _policy_file_value(root, key):
    """A key the project's policy file itself sets (not a default)."""
    f = Path(root) / POLICY_FILE
    try:
        return json.loads(f.read_text(encoding="utf-8-sig")).get(key)
    except (OSError, ValueError):
        return None


def search_chain(root, asked=None):
    """The engines a search may use, in order: what the person asked
    (--chain), within the policy's search_chain when it has one."""
    pol = load_policy(root)
    allowed = pol.get("search_chain")
    if allowed is not None:
        if not isinstance(allowed, list) or not allowed:
            die("the policy's search_chain is a list of engines")
        bad = [e for e in allowed if e not in SEARCH_ENGINES]
        if bad:
            die("the policy's search_chain names %s; engines are %s" % (
                ", ".join(bad), ", ".join(SEARCH_ENGINES)))
    if asked:
        chain = [e.strip() for e in asked.split(",") if e.strip()]
        bad = [e for e in chain if e not in SEARCH_ENGINES]
        if bad:
            die("no engine %s; there are %s" % (", ".join(bad),
                                                ", ".join(SEARCH_ENGINES)))
        if allowed is not None:
            out = [e for e in chain if e not in allowed]
            if out:
                die("the policy's search_chain (%s) does not allow %s" % (
                    ", ".join(allowed), ", ".join(out)))
        return chain
    return list(allowed) if allowed else None


def _one(engine, query, top, lang):
    """One engine: (hits, None), or (None, why it failed)."""
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            return web(query, engine, top, lang)[1], None
    except SystemExit:
        return None, re.sub(r"^error:\s*", "", err.getvalue().strip()) or \
            "failed"


def _key(url):
    u = urllib.parse.urlparse(url or "")
    return (u.netloc.lower().removeprefix("www."), u.path.rstrip("/"),
            u.query)


def web_chain(query, chain, on_fail="stop", top=5, lang="en", merge=False):
    """The engines of the chain in order. Returns (used, hits, failures):
    used the engines that answered, failures (engine, why). A hit found by
    two engines is kept once, with both named."""
    used, hits, failures, seen = [], [], [], {}
    for engine in chain:
        got, why = _one(engine, query, top, lang)
        if got is None:
            failures.append((engine, why))
            if on_fail == "next":
                continue
            break
        used.append(engine)
        for h in got:
            k = _key(h.get("url"))
            if k in seen:
                if engine not in seen[k]["engines"]:
                    seen[k]["engines"].append(engine)
                continue
            h = dict(h, engines=[engine], evidence="unverified")
            seen[k] = h
            hits.append(h)
        if not merge:
            break
    return used, hits, failures


def full_text(hits, how="tawjih", limit=1500):
    """Each hit's page as text: fetched by Tawjih itself, or through
    r.jina.ai when the person asks for it. Returns what failed."""
    failed = []
    for h in hits:
        try:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                if how == "jina":
                    text, _, _ = get(url_of("jina") + h["url"])
                    h["full"] = text[:limit]
                else:
                    h["full"] = fetch(h["url"], limit)["text"]
        except SystemExit:
            failed.append(h["url"])
    return failed


def local_hits(st, query, top=5):
    """This computer's files, by words (for --on-fail local): their titles
    and human and science faces only. The machine face, and files tagged
    private, are left out: this output may reach the assistant's model."""
    out = []
    ids = [i for i, n in st.nodes.items()
           if not ({t.lower() for t in n.tags} & PRIVATE_TAGS)]
    for score, c in search_ranked(st, query, ids, (
            "title", "human", "reading"), False, top):
        n = st.nodes.get(c[0])
        out.append({"title": "%s %s" % (st.number(c[0]), n.title if n
                                         else c[0]),
                    "url": "", "snippet": c[2][:300], "engines": ["local"],
                    "evidence": "unverified"})
    return out


def _arxiv(query, top):
    text, _, _ = get(url_of("arxiv"), {"search_query": "all:" + query,
                                       "max_results": top})
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        die("arXiv did not answer Atom")
    out = []
    for e in root.findall("a:entry", ns):
        out.append({
            "title": _norm_space(e.findtext("a:title", "", ns)),
            "authors": [_norm_space(a.findtext("a:name", "", ns))
                        for a in e.findall("a:author", ns)],
            "year": (e.findtext("a:published", "", ns) or "")[:4],
            "url": e.findtext("a:id", "", ns), "source": "arxiv",
            "doi": e.findtext("{http://arxiv.org/schemas/atom}doi", "")})
    return out


def _crossref(query, top):
    d = get_json(url_of("crossref"), {"query": query, "rows": top})
    return [_crossref_item(i) for i in d.get("message", {}).get("items", [])]


def _crossref_item(i):
    year = ""
    for k in ("published-print", "published-online", "issued", "created"):
        parts = (i.get(k) or {}).get("date-parts") or [[None]]
        if parts[0] and parts[0][0]:
            year = str(parts[0][0])
            break
    doi = i.get("DOI", "")
    return {"title": _norm_space(" ".join(i.get("title") or [""])),
            "authors": [" ".join(x for x in (a.get("given"), a.get("family"))
                                 if x) or a.get("name", "")
                        for a in i.get("author", [])],
            "year": year, "doi": doi, "source": "crossref",
            "url": "https://doi.org/" + doi if doi else i.get("URL", ""),
            "venue": " ".join(i.get("container-title") or []),
            "volume": i.get("volume", ""), "issue": i.get("issue", ""),
            "pages": i.get("page", ""), "publisher": i.get("publisher", "")}


def _openalex(query, top):
    d = get_json(url_of("openalex"), {"search": query, "per-page": top})
    out = []
    for w in d.get("results", []):
        doi = (w.get("doi") or "").replace("https://doi.org/", "")
        out.append({"title": w.get("display_name") or w.get("title") or "",
                    "authors": [a.get("author", {}).get("display_name", "")
                                for a in w.get("authorships", [])],
                    "year": str(w.get("publication_year") or ""),
                    "doi": doi, "source": "openalex",
                    "url": "https://doi.org/" + doi if doi else w.get("id"),
                    "cited_by": w.get("cited_by_count")})
    return out


PAPER_SOURCES = {"arxiv": _arxiv, "crossref": _crossref,
                 "openalex": _openalex}


def papers(query, sources=("arxiv", "crossref", "openalex"), top=5):
    out, failed = [], []
    for s in sources:
        try:
            out += PAPER_SOURCES[s](query, top)
        except SystemExit as e:
            failed.append("%s: %s" % (s, e.code))
    seen, kept = set(), []
    for p in out:                              # one paper, one line
        key = (p.get("doi") or "").lower() or _norm(p["title"])
        if key and key not in seen:
            seen.add(key)
            kept.append(p)
    if not kept and failed:
        die("; ".join(failed))
    return kept, failed


def cite(doi):
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi.strip(),
                 flags=re.I)
    if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        die("not a DOI: %s" % doi)
    d = get_json(url_of("crossref") + "/" + urllib.parse.quote(doi, safe=""))
    return _crossref_item(d.get("message", {}))


def _norm_space(t):
    return re.sub(r"\s+", " ", t or "").strip()


def reference(p):
    """One reference line (author, year, title, venue, DOI)."""
    names = p.get("authors") or []
    who_ = ", ".join(names[:3]) + (" et al." if len(names) > 3 else "")
    bits = ["%s (%s)" % (who_ or "(no author)", p.get("year") or "n.d."),
            (p.get("title") or "").rstrip(".")]
    venue = p.get("venue") or ""
    if p.get("volume"):
        venue += " %s" % p["volume"]
        if p.get("issue"):
            venue += "(%s)" % p["issue"]
    if p.get("pages"):
        venue += ", %s" % p["pages"]
    line = ". ".join(b for b in bits if b) + "."
    if venue.strip():
        line += " " + venue.strip() + "."
    if p.get("doi"):
        line += " https://doi.org/" + p["doi"]
    elif p.get("url"):
        line += " " + p["url"]
    return line


def _ref_note(p):
    """A paper's reference without its title (the list shows that)."""
    names = p.get("authors") or []
    who_ = ", ".join(names[:3]) + (" et al." if len(names) > 3 else "")
    bits = ["%s (%s)" % (who_ or "(no author)", p.get("year") or "n.d."),
            p.get("venue") or ""]
    if p.get("doi"):
        bits.append("https://doi.org/" + p["doi"])
    return ". ".join(b for b in bits if b)


def bibtex(p):
    first = (p.get("authors") or ["anon"])[0].split()[-1:] or ["anon"]
    key = re.sub(r"\W", "", first[0].lower()) + (p.get("year") or "")
    fields = [("title", p.get("title")), ("author", " and ".join(
        p.get("authors") or [])), ("year", p.get("year")),
        ("journal", p.get("venue")), ("volume", p.get("volume")),
        ("number", p.get("issue")), ("pages", p.get("pages")),
        ("doi", p.get("doi")), ("url", p.get("url"))]
    body = ",\n".join("  %s = {%s}" % (k, v) for k, v in fields if v)
    return "@article{%s,\n%s\n}" % (key or "ref", body)


# -------------------------------------------------------------- records
def record(root, kind, asked, sources, **extra):
    d = root / "history" / "research"
    d.mkdir(parents=True, exist_ok=True)
    rid = "R-%s-%s" % (time.strftime("%Y%m%d-%H%M%S"), secrets.token_hex(2))
    rec = {"schema": RESEARCH_SCHEMA, "id": rid, "kind": kind,
           "asked": asked, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "by": actor(), "sources": sources}
    rec.update(extra)
    (d / (rid + ".json")).write_text(json.dumps(rec, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    return rid


def research_records(root):
    d = Path(root) / "history" / "research"
    out = []
    for f in sorted(d.glob("R-*.json")) if d.is_dir() else []:
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except ValueError:
            pass                        # a broken record is left out
    return out


def research_events(root):
    return [{"time": r.get("at"), "kind": "research",
             "name": "%s %s" % (r.get("kind"), r.get("asked")),
             "status": r.get("status", "ok"), "by": r.get("by"),
             "ref": r.get("id"),
             "details": {"sources": [s.get("url") for s in r.get("sources",
                                                                 [])][:20]}}
            for r in research_records(root)]


def _save(st, ref, text, why):
    n = st.nodes[st.resolve(ref)]
    base = (n.reading or "").rstrip()
    f = stage_change(st, n, "reading", (base + "\n\n" if base else "") +
                     text.rstrip() + "\n", why)
    print("staged for the reading side of %s (%s); a person applies it "
          "with: tawjih stage --apply %s" % (st.number(n.id), f.name,
                                            st.number(n.id)))


# ------------------------------------------------------ the results list
# What web and papers find goes into one list (قائمة النتائج): each item
# with its title, the topic it was found for, its address and a note; and
# tools on it: open, deep (a deeper look, in an answer style), bring (into
# the library or a reading side), drop, note.
DEEP = [None]   # set by tawjih.styles: (st, item, a, fetch, record) -> text
KEEP = [None]   # set by tawjih.saved: keep an answer, give its id


def _list_file(root):
    return Path(root) / "history" / "research" / "list.json"


def load_list(root):
    f = _list_file(root)
    if not f.is_file():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        die("%s is not readable JSON" % f)
    return data if isinstance(data, list) else []


def save_list(root, items):
    f = _list_file(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")


def add_to_list(root, topic, hits, kind, rid):
    """Add what a search found; an address already there is not added
    again. Returns the items added (or found again)."""
    items = load_list(root)
    by_url = {i["url"]: i for i in items if i.get("url")}
    n = max([i["n"] for i in items] or [0])
    out = []
    for h in hits:
        url = h.get("url") or ""
        if url in by_url:
            out.append(by_url[url])
            continue
        n += 1
        item = {"n": n, "title": _norm_space(h.get("title") or url),
                "topic": topic, "url": url, "kind": kind, "from": rid,
                "note": _norm_space(h.get("note") or h.get("snippet") or
                                    "")[:400],
                "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        items.append(item)
        by_url[url] = item
        out.append(item)
    save_list(root, items)
    return out


def list_item(root, ref):
    try:
        n = int(str(ref).lstrip("#"))
    except ValueError:
        die("give the item's number (tawjih research items)")
    for i in load_list(root):
        if i["n"] == n:
            return i
    die("no item %s in the list (tawjih research items)" % ref)


TOOLS = ("الأدوات / tools: research open N (افتح) · research deep N "
         "[--style S] (تعمّق) · research bring N [--save REF] (اجلب) · "
         "research drop N (أزل) · research note N TEXT (ملاحظة)")


def show_items(items, topic=None):
    """The list as the person sees it: number, title, topic, address,
    note; the tools once at the end."""
    if topic:
        items = [i for i in items if topic.casefold() in (
            i.get("topic") or "").casefold()]
    if not items:
        return "القائمة فارغة / the list is empty (research web QUERY)"
    lines = []
    for i in items:
        lines.append("%d. %s" % (i["n"], i["title"]))
        lines.append("   الموضوع / topic: %s" % i.get("topic", ""))
        lines.append("   الرابط / link: %s" % i.get("url", ""))
        if i.get("note"):
            lines.append("   ملاحظة / note: %s" % i["note"])
        if i.get("brought"):
            lines.append("   جُلب / brought: %s" % i["brought"])
    return "\n".join(lines) + "\n\n" + TOOLS


def _bring(st, item, a):
    """The page's text into the library (a book the study and query
    commands can read), or staged for a file's reading side (--save)."""
    page = fetch(item["url"], 200000)
    text = "# %s\n\nSource: %s (%s)\n\n%s\n" % (
        page["title"], page["url"], time.strftime("%Y-%m-%d"), page["text"])
    if a.save:
        _save(st, a.save, text, "research bring %d: %s" % (item["n"],
                                                           item["title"]))
        return "reading side of %s (staged)" % a.save
    import argparse
    import tempfile
    from .library import cmd_deposit
    safe = re.sub(r"[^\w\-]+", "_", item["title"])[:60] or "page"
    d = Path(tempfile.mkdtemp(prefix="tawjih-bring-"))
    f = d / (safe + ".md")
    f.write_text(text, encoding="utf-8")
    try:
        cmd_deposit(argparse.Namespace(project=str(st.root), file=str(f),
                                       part=None))
    finally:
        f.unlink()
        d.rmdir()
    return "library"


def cmd_list_action(a, st):
    root = st.root
    act = a.action
    if act == "items":
        print(show_items(load_list(root), " ".join(a.words).strip() or
                         None))
        return 0
    if not a.words:
        die("research %s needs an item's number" % act)
    item = list_item(root, a.words[0])
    if act == "drop":
        save_list(root, [i for i in load_list(root) if i["n"] != item["n"]])
        print("أُزيل من القائمة / dropped %d: %s" % (item["n"],
                                                     item["title"]))
        return 0
    if act == "note":
        text = " ".join(a.words[1:]).strip()
        items = load_list(root)
        for i in items:
            if i["n"] == item["n"]:
                i["note"] = text
        save_list(root, items)
        print("ملاحظة %d / note %d: %s" % (item["n"], item["n"], text))
        return 0
    if act == "open":
        if os.environ.get("TAWJIH_ASSISTANT"):
            die("opening a page in the browser is the person's")
        check_url(item["url"])
        import webbrowser
        if not webbrowser.open(item["url"]):
            print(item["url"])
        print("فُتح / opened: %s" % item["url"])
        return 0
    require_web(root)
    guard(st, item["url"])
    if act == "bring":
        where = _bring(st, item, a)
        items = load_list(root)
        for i in items:
            if i["n"] == item["n"]:
                i["brought"] = where
        save_list(root, items)
        record(root, "bring", item["url"], [{"title": item["title"],
                                             "url": item["url"]}],
               to=where)
        print("جُلب / brought %d: %s -> %s" % (item["n"], item["title"],
                                               where))
        return 0
    if act == "deep":
        if DEEP[0] is None:
            die("deep needs Tawjih's answer styles (tawjih styles)")
        print(DEEP[0](st, item, a, fetch, record))
        return 0
    die("unknown list action %s" % act)


# ------------------------------------------------------------------ CLI
def cmd_research(a):
    st = Store(a.project)
    root = st.root
    if a.action in ("items", "open", "deep", "bring", "drop", "note"):
        return cmd_list_action(a, st)
    if a.action == "list":
        for r in research_records(root)[-(a.top or 30):]:
            print("%s  %-6s  %s  (%d sources)" % (
                r["id"], r["kind"], r["asked"], len(r.get("sources", []))))
        return 0
    if a.action == "show":
        rid = (a.words or [""])[0]
        for r in research_records(root):
            if r["id"] == rid:
                print(json.dumps(r, ensure_ascii=False, indent=2))
                return 0
        die("no research record %s (research list)" % rid)
    asked = " ".join(a.words).strip()
    if not asked:
        die("research %s needs %s" % (a.action, {
            "fetch": "a URL", "cite": "a DOI"}.get(a.action, "a query")))
    require_web(root)
    guard(st, asked)
    top = a.top or 5
    text = saved = ""
    if a.action == "fetch":
        page = fetch(asked, a.max)
        srcs = [{"title": page["title"], "url": page["url"]}]
        rid = record(root, "fetch", asked, srcs, chars=page["chars"])
        text = "# %s\n%s\n\n%s%s" % (page["title"], page["url"], page["text"],
                                     "\n\n[... %d more characters]" % (
                                         page["chars"] - len(page["text"]))
                                     if page["chars"] > len(page["text"])
                                     else "")
        saved = "## %s\nSource: %s (%s)\n\n%s" % (
            page["title"], page["url"], time.strftime("%Y-%m-%d"),
            page["text"])
    elif a.action == "web":
        pol = load_policy(root)
        if a.engine and a.chain:
            die("--engine or --chain, not both")
        # --chain, or the policy's search_chain; one --engine is a chain
        # of one, still within the policy's
        chain = search_chain(root, a.chain or a.engine)
        on_fail = a.on_fail or pol.get("search_on_fail") or "stop"
        if on_fail not in ON_FAIL:
            die("on a failure: %s" % ", ".join(ON_FAIL))
        own = _policy_file_value(root, "search_on_fail")
        strict = ["next", "local", "stop"]
        if own and strict.index(on_fail) < strict.index(own):
            die("the policy's search_on_fail is %s; --on-fail %s would "
                "loosen it" % (own, on_fail))
        if chain:
            used, hits, failures = web_chain(asked, chain, on_fail, top,
                                             a.lang, a.merge)
        else:
            engine, hits = web(asked, a.engine, top, a.lang)
            used, failures = [engine], []
            hits = [dict(h, engines=[engine], evidence="unverified")
                    for h in hits]
        local = False
        if not used and failures:
            if on_fail != "local":
                die("no engine answered: %s" % "; ".join(
                    "%s: %s" % f for f in failures))
            hits, local = local_hits(st, asked, top), True
        fetched = []
        if (a.full or a.extract) and hits and not local:
            how = a.extract or "tawjih"
            failed = full_text(hits, how)
            fetched = [h["url"] for h in hits if h.get("full")]
        srcs = [{"title": h["title"], "url": h["url"],
                 "engines": h.get("engines")} for h in hits]
        rid = record(root, "web", asked, srcs,
                     engine=",".join(used) or ("local" if local else None),
                     chain=chain, failed=["%s: %s" % f for f in failures],
                     extract=(a.extract or "tawjih") if fetched else None,
                     fetched=fetched)
        for h in hits:
            if len(h.get("engines", [])) > 1:
                h["snippet"] = "[%s] %s" % ("+".join(h["engines"]),
                                            h.get("snippet", ""))
        if local:
            text = "\n".join("%s\n  %s" % (h["title"], h["snippet"])
                             for h in hits) or "nothing found here either"
            text = "(no engine answered; this computer's files only)\n" + \
                text
        else:
            text = show_items(add_to_list(root, asked, hits, "web", rid)) \
                if hits else "nothing found"
        for h in hits:
            if h.get("full"):
                text += "\n\n## %s\n%s\n%s" % (h["title"], h["url"],
                                                h["full"])
        if failures:
            text += "\n(%s %s)" % (
                "answered: %s;" % ", ".join(used) if used else "",
                "failed: " + "; ".join("%s: %s" % f for f in failures))
        text += "\n(every result is unverified until a person raises it)"
        saved = "## Web: %s (%s, %s)\n\n" % (
            asked, ",".join(used) or "local", time.strftime("%Y-%m-%d")) + \
            "\n".join("- [%s](%s)" % (h["title"], h["url"]) for h in hits)
    elif a.action == "papers":
        srcs_ = tuple(a.source) if a.source else ("arxiv", "crossref",
                                                  "openalex")
        found, failed = papers(asked, srcs_, top)
        srcs = [{"title": p["title"], "url": p["url"], "doi": p.get("doi"),
                 "source": p["source"]} for p in found]
        rid = record(root, "papers", asked, srcs, failed=failed)
        text = show_items(add_to_list(root, asked, [
            {"title": p["title"], "url": p["url"],
             "note": "%s [%s]" % (_ref_note(p), p["source"])}
            for p in found], "papers", rid)) if found else "nothing found"
        if failed:
            text += "\n(not reached: %s)" % "; ".join(failed)
        saved = "## References: %s\n\n" % asked + "\n".join(
            "- " + reference(p) for p in found)
    elif a.action == "cite":
        p = cite(asked)
        srcs = [{"title": p["title"], "url": p["url"], "doi": p["doi"]}]
        rid = record(root, "cite", asked, srcs)
        text = reference(p) + "\n\n" + bibtex(p)
        saved = "- " + reference(p)
    print(text)
    print("\n(recorded as %s)" % rid)
    if a.save:
        _save(st, a.save, saved, "research %s: %s (%s)" % (a.action, asked,
                                                          rid))
    return 0


def add_research_parser(sub):
    s = sub.add_parser(
        "research", aliases=["بحث"],
        help="look things up outside this computer (the web, papers, a "
        "page, a DOI) with the policy's allow_web; sources are recorded; "
        "private files are never sent")
    s.add_argument("action", choices=["web", "papers", "fetch", "cite",
                                      "list", "show", "items", "open",
                                      "deep", "bring", "drop", "note"],
                   help="web, papers: search, and add what is found to the "
                   "results list; items: the list (قائمة النتائج); open N "
                   "(افتح), deep N --style S (تعمّق), bring N (اجلب: into "
                   "the library, or --save REF), drop N (أزل), note N "
                   "TEXT; list, show: the research records")
    s.add_argument("words", nargs="*", metavar="QUERY|URL|DOI|ID")
    s.add_argument("--engine", choices=SEARCH_ENGINES,
                   help="web: default the first set up of SEARXNG_URL, "
                   "BRAVE_API_KEY, TAVILY_API_KEY, EXA_API_KEY, else "
                   "Wikipedia")
    s.add_argument("--chain", help="web: engines to try in order, such as "
                   "searxng,brave,tavily (within the policy's search_chain)")
    s.add_argument("--on-fail", choices=ON_FAIL,
                   help="web: on a failure stop (default), next (the next "
                   "engine, said), local (this computer's files only)")
    s.add_argument("--merge", action="store_true",
                   help="web: ask every engine of the chain; addresses found "
                   "twice shown once")
    s.add_argument("--full", action="store_true",
                   help="web: each result's page too, fetched by Tawjih")
    s.add_argument("--extract", choices=["jina"],
                   help="web: fetch the pages through r.jina.ai (a third "
                   "party; recorded)")
    s.add_argument("--lang", default="en", help="web with Wikipedia: its "
                   "language (en, ar ...)")
    s.add_argument("--source", action="append",
                   choices=sorted(PAPER_SOURCES),
                   help="papers: only these (repeat)")
    s.add_argument("--top", type=int, help="results (default 5)")
    s.add_argument("--max", type=int, default=6000,
                   help="fetch: characters shown (default 6000)")
    s.add_argument("--save", metavar="REF",
                   help="stage the result for REF's reading side")
    s.add_argument("--style", help="deep: the answer style (tawjih styles)")
    s.add_argument("--keep", action="store_true",
                   help="deep: save the answer with its own id (tawjih "
                   "saved)")
    s.set_defaults(fn=cmd_research)


__all__ = ["KEEP", "load_list", "show_items", "SEARCH_ENGINES", "PAPER_SOURCES", "RESEARCH_SCHEMA", "add_research_parser",
           "bibtex", "check_url", "cite", "cmd_research", "fetch", "guard",
           "html_text", "papers", "private_leak", "record", "reference",
           "require_web", "research_events", "research_records", "web"]
