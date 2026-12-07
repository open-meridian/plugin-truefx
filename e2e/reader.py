"""The e2e's reader: a `reporting` plugin on the SDK, standing in for the
reading roles, so the lake has someone whose reads it asks this plugin for.
It holds `custody` beside `reporting` only so that it can name the
currencies it asks about by resolving their ISO codes (W3.1), and `signal`
to read and hear quotes (`reporting` reads none).

It is not the plugin, and is never built into its image: `make e2e` runs it
from this file in a container of the plugin's image, which carries the SDK,
beside the plugin on core's harness. It answers its page as JSON for the
harness's runner (`page --instance reader --level read PATH`):

  /resolve                                    the currencies' IDs, by code;
  /follow?subject=ID...                       hears prices and quotes recorded
                                              for them;
  /heard                                      what it heard;
  /prices?subject=ID[&date=D][&kind=K][&dataset=D]
                                              one read: its rows, and what it
                                              left unanswered and why;
  /quotes?subject=ID                          the latest quotes in force;
  /bars?subject=ID&interval=NS[&dataset=D]    the latest bars of that length
                                              in force, and what it left
                                              unanswered and why.

Standard library and the SDK only; every amount stays text, never a float.
"""

import asyncio
import http.server
import json
import threading
import urllib.parse

import meridian
from meridian import Interface, Page, SourceChoice
from meridian.operations import as_decimal, as_money
from meridian.plugin.v1 import operations_pb2 as ops
from meridian.roles import custody, reporting, signal

PORT = 8088
LOOP = asyncio.new_event_loop()
CODES = ("EUR", "USD", "JPY", "GBP")


def price_json(price):
    meta, money = price.meta, as_money(price.price)
    return {
        "dataset": meta.source.dataset,
        "venue_id": meta.source.venue_id,
        "row_key": meta.row_key,
        "version": meta.version,
        "business_date": meta.business_date,
        "subject": meta.subjects[0].entity_id if meta.subjects else "",
        "kind": ops.PriceKind.Name(price.kind),
        "amount": str(money.amount),
        "instrument_id": money.instrument_id,
        "currency_code": money.currency_code,
        "published": [t.at_ns for t in meta.source_times
                      if t.kind == ops.SOURCE_TIME_KIND_PUBLISHED],
        "raw": meta.raw.key,
    }


def quote_json(quote):
    meta = quote.meta
    side = lambda field: str(as_money(getattr(quote, field)).amount) if quote.HasField(field) else ""  # noqa: E731
    return {
        "dataset": meta.source.dataset,
        "row_key": meta.row_key,
        "business_date": meta.business_date,
        "bid": side("bid"),
        "ask": side("ask"),
        "sized": quote.HasField("bid_quantity") or quote.HasField("ask_quantity"),
        "raw": meta.raw.key,
    }


def bar_json(bar):
    meta = bar.meta
    amount = lambda field: str(as_money(getattr(bar, field)).amount)  # noqa: E731
    return {
        "dataset": meta.source.dataset,
        "row_key": meta.row_key,
        "version": meta.version,
        "business_date": meta.business_date,
        "subject": meta.subjects[0].entity_id if meta.subjects else "",
        "open": amount("open"),
        "high": amount("high"),
        "low": amount("low"),
        "close": amount("close"),
        "instrument_id": as_money(bar.close).instrument_id,
        "volume": str(as_decimal(bar.volume)),
        "valid_from_ns": meta.valid_from_ns,
        "valid_until_ns": meta.valid_until_ns,
        "published": [t.at_ns for t in meta.source_times
                      if t.kind == ops.SOURCE_TIME_KIND_PUBLISHED],
        "raw": meta.raw.key,
    }


def unanswered_json(answer):
    return [{"subject": u.subject.entity_id, "dataset": u.dataset,
             "reason": ops.UnansweredReason.Name(u.reason)} for u in answer.unanswered]


class Reader:
    """What the stand-in holds and answers: the records it named, what it
    heard, and its three role classes (SDK 0.35: each role one class, its
    acts made through it), which share it."""

    def __init__(self):
        self.heard = []
        self.quotes = []
        self.following = ()
        self.ids = {}
        self.custody = Custody(self)
        self.reporting = Reporting(self)
        self.signal = Signal(self)

    async def resolve(self):
        for code in CODES:
            if code not in self.ids:
                found = await self.custody.resolve_identifier(
                    identifiers=[ops.Identifier(scheme="iso4217", value=code)])
                if not found.instrument_id:
                    raise RuntimeError(f"{code} did not resolve: {found}")
                self.ids[code] = found.instrument_id
        return dict(self.ids)

    async def answer(self, path, query):
        one = lambda name: query.get(name, [""])[0]  # noqa: E731
        if path == "/resolve":
            return await self.resolve()
        if path == "/follow":
            if not self.following:
                # The one stream opened again naming them (SDK 0.35, ruling
                # 1013).
                self.following = tuple(query["subject"])
                self.reporting.hear_again()
            return {"following": query["subject"]}
        if path == "/datasets":
            # The lake's datasets as a reader lists them (contract v27): each
            # one's declared delay and its last liveness.
            answer = await self.reporting.list_datasets()
            return {"datasets": [
                {"dataset": d.dataset, "declared_delay_ns": d.declared_delay_ns,
                 "liveness": [item.alive_at_ns for item in d.liveness]}
                for d in answer.datasets]}
        if path == "/heard":
            return {"heard": self.heard, "quotes": self.quotes}
        if path == "/quotes":
            answer = await self.signal.list_quotes(
                subjects=[meridian.SubjectRef(entity_id=s) for s in query["subject"]])
            return {"quotes": [quote_json(q) for q in answer.quotes],
                    "unanswered": unanswered_json(answer)}
        if path == "/bars":
            asked = {"subjects": [meridian.SubjectRef(entity_id=s) for s in query["subject"]],
                     "interval_ns": int(one("interval") or 0)}
            if one("dataset"):
                asked["sources"] = SourceChoice(named_datasets=[one("dataset")])
            answer = await self.reporting.list_bars(**asked)
            return {"bars": [bar_json(b) for b in answer.bars],
                    "unanswered": unanswered_json(answer)}
        if path == "/prices":
            asked = {"subjects": [meridian.SubjectRef(entity_id=s) for s in query["subject"]]}
            if one("dataset"):
                asked["sources"] = SourceChoice(named_datasets=[one("dataset")])
            if one("kind"):
                asked["kinds"] = [one("kind")]
            if one("date"):
                asked["business_date"] = one("date")
            answer = await self.reporting.list_prices(**asked)
            return {"prices": [price_json(p) for p in answer.prices],
                    "unanswered": unanswered_json(answer)}
        return {"page": "the e2e's reader"}


class Custody(custody.Role):
    """`custody`: names the currencies' records by their ISO codes."""

    def __init__(self, reader):
        self.reader = reader


class Reporting(reporting.Role):
    """`reporting`: reads prices and the datasets, and hears the prices
    recorded for the subjects it follows."""

    # It hears what is recorded once it follows, as `receive` did.
    seed = False

    def __init__(self, reader):
        self.reader = reader

    def subjects(self):
        return self.reader.following

    async def on_prices_recorded(self, heard):
        self.reader.heard.append(price_json(heard.message.price))


class Signal(signal.Role):
    """`signal`: reads and hears quotes, which `reporting` does not read."""

    # It hears what is recorded once it follows, as `receive` did.
    seed = False

    def __init__(self, reader):
        self.reader = reader

    def subjects(self):
        return self.reader.following

    async def on_quotes_recorded(self, heard):
        self.reader.quotes.append(quote_json(heard.message.quote))


def serve(reader):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            asked = reader.answer(parsed.path, urllib.parse.parse_qs(parsed.query))
            future = asyncio.run_coroutine_threadsafe(asked, LOOP)
            try:
                body, status = json.dumps(future.result(timeout=60), sort_keys=True), 200
            except Exception as failed:  # said on the page, for the run to quote
                body, status = json.dumps({"failed": f"{type(failed).__name__}: {failed}"}), 500
            data = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_args):
            pass

    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


#: What the stand-in registers, its whole declaration (contract v25): the
#: e2e prints it with meridian-declaration and the harness holds the
#: stand-in's registration to it.
DECLARATION = meridian.Declaration(
    interface=Interface(PORT, "The e2e's reader",
                        pages=[Page("/", "Prices", levels=["read"], roles=["reporting"])]),
)


def main():
    reader = Reader()
    threading.Thread(target=serve, args=(reader,), daemon=True).start()
    # SDK 0.35: its role classes registered on one connection, which hears
    # one stream for them, until the harness stops it. Contract v25: what the
    # stand-in registers is its declaration.
    LOOP.run_until_complete(meridian.run_async(
        declaration=DECLARATION,
        roles=[reader.custody, reader.reporting, reader.signal],
    ))  # fmt: skip


if __name__ == "__main__":
    asyncio.set_event_loop(LOOP)
    main()
