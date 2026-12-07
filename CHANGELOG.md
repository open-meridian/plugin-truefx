# Changelog

## 0.8.0

SDK 0.38.0, contract 31: runs on a core of contract 31, which refuses older plugins.

- The daily dataset records its liveness: the poll that confirmed its forming day, while a standing want keeps it current.

## 0.7.1

SDK 0.37.1: waits for a lost sidecar; a raw record kept from two threads at
once waits instead of being dropped; its storage is read once registered, on
an instance run as shards or with a standby pod the shard's own folder.

## 0.7.0

On open-meridian 0.36.0, contract 30, as 0.6.0.

- **One-minute bars on `live`** (item 95: TrueFX's live data recorded
  thinned, one row per pair per minute, never every tick). `live` declares
  `meridian.v1.Bar` beside its quotes and mids. A want of bars on it a
  minute long (`interval_ns` 60 s, or 0) is kept current with each pair's
  minute as it closes: the open, high, low and close of the mid over the
  ticks polled in it, valid over the minute, published at its end, volume
  0, keyed `<PAIR>:1m:<the minute's first millisecond>`, recorded once
  (`minutes.py`). A pair with no tick in a minute has no bar; the minute the
  plugin starts in, and one in which a poll failed or TrueFX lost the
  session, is not heard whole and is never a bar, so a restart records no
  bar twice and none is made up. A want asked once before any minute closed
  is `source_silent`; bars of any other length are `not_covered`.
- The bars are judged at the edge apart from the quotes and mids, and not
  aged: the live dataset's liveness and feed delay are as they were.
- The Datasets page says live bars are a minute long; its Served row lists
  `Price, Quote, Bar` for `live`. README and docs/ (Overview, Pages,
  Troubleshooting) describe the bars; the e2e keeps a standing want of
  bars on `live` current.

## 0.6.0

On open-meridian 0.36.0, contract 30, on core aae501d's harness (chart
0.1.538); `meridian` 0.1.60 in the check.

- **TrueFX's terms and pricing in words** (ruling 1032): each dataset's
  `licence_default` is gone, and `terms_and_pricing` describes TrueFX's
  service as truefx.com does -- Integral's indicative rates, free, 10 pairs
  without an account and 27 with one, history files for account holders --
  shown on Data sources and in the Datasets page's row details. The licence
  a deployment admin sets is the one enforced; the plugin states none.
- **How a gap is recovered** (`gap_recovery`): `daily` by `backfill` (the
  lake asks for the days again, built again from the polls and the history
  files held); `live` `stream_only` (a missed tick is never served again).
  No `sessions_calendar_id` yet: the platform's calendar master holds no FX
  week calendar, so readers keep the SDK's `sessions.FX_WEEK`.
- **Row keys checked against the lake's rule 5** (ruled 2026-11-12): a
  day's rows (`EURUSD:close:<day>`, `:bid:`, `:ask:`, `:1d:`) are restated
  as the day fills and when a history file replaces a day built from polls,
  always over the same day and the same base currency; a live quote or mid
  is keyed by its own millisecond and never restated. No restatement
  changes a row's valid time or first subject.
- Pins: core's runtime and harness images at `aae501d`, by digest.

## 0.5.0

On open-meridian 0.35.2, contract v29 (rulings 1001 to 1005 and 1009 to 1023:
each role one class), on core v29's harness.

- **Each role one class:** `Work` is the data role's class
  (`meridian.roles.data.Role`), its acts made on itself (ruling 1023), and
  `Latency` given it. `__main__`'s `Lake` adds its lifecycle and is
  registered with `meridian.run`, which delivers the settings to
  `on_settings` before anything is heard, hands it the lake's wants, serves
  the pages and sets the figures (`figures_now`); its polling, health and
  feed delay are its `run`, started again after a backoff should it fail
  (was: the process exited), and the days being built are saved in
  `on_stop`. The hand-wired tasks and signal handling are gone; `built`
  answers the parts a source switch takes, not a second `Work`.
- **The settings, typed:** `on_settings` receives the declared class, whose
  `.values` (open-meridian 0.35.2) holds the storage kind's window settings
  beside its fields, read as before.
- **The suite's v29 cases:** a derived series and a pool's factor not
  presented, with why.
- **Tests and preview:** the role class bound to the suite's `Recorder`
  (`recorder.bind`), what it hears handed by `recorder.hear`.
- **e2e:** the reader's three roles (custody, reporting, signal) each a role
  class, run with `meridian.run_async`, hearing only what is recorded once it
  follows (`seed = False`), as its `receive` did.
- **The pins:** open-meridian 0.35.2 and plugin-python:0.35.2 by tag and
  digest (`meridian plugin migrate --to 0.35.1`, then `--to 0.35.2`); core v29's runtime and
  harness at `1ae36f0` (chart 0.1.339) by digest; `meridian` 0.1.57 in
  check.yaml (was 0.1.52).

## 0.4.1

SDK 0.33.4: raw-record writes and enum conversion fixes (ruling 937).

- **The pins:** open-meridian 0.33.1 to 0.33.4, and plugin-python:0.33.4 by tag
  and digest (`meridian plugin migrate --to 0.33.4`: only the pins move).

## 0.4.0

On open-meridian 0.33.1, contract v28 (plugin-common-v28), on core v28's
harness.

- **The feed delay, reported** (ruling 518, required again from contract
  v28): each row recorded unasked or for a standing want has its age at
  the edge recorded (`Work.latency`, a `roles.Latency` `__main__` gives it),
  reported every 10 seconds (`ReportLatency`).
- **The edge's checks** (ruling 424): the same rows judged by the SDK's
  `quality.EdgeChecks` on the plugin's clock, as the SDK's `Wants.record`
  does for the plugins on it; `a-crossed-quote-is-recorded-invalid` is
  presented on a euro quote whose bid is above its offer.
- **Not presented** (ruling 602): option chains, filings, holdings,
  dividends and ratings, which TrueFX never states; the duplicate and gap
  cases, since its rates are polled and number no message.
- **`meridian plugin migrate`** (to_0_33_0, to_0_33_1): e2e/reader.py's and
  work.py's SubjectRefs are `meridian.SubjectRef` (ruling 599).
- **The pins:** open-meridian 0.33.1 and plugin-python:0.33.1 by tag and
  digest; core v28's runtime and harness at `8def82a` (chart 0.1.313) by
  digest; `meridian` stays 0.1.52 in check.yaml.
- The README's "Not released" line is gone.

## 0.3.0

On open-meridian 0.32.2, contract v27: the live dataset's liveness recorded,
the datasets' delay declared, and the suite's v27 cases mapped or not
presented honestly. The rows it records are unchanged.

- **Liveness** (contract v27, W10.4; ruling 418). While a standing want
  keeps `live` current, each poll TrueFX answers is recorded as the
  dataset's sign of life (`RecordLiveness`, `Work.alive`), once a poll, at
  the poll's time. An authenticated session answers only the pairs that
  moved, so an empty answer is TrueFX's heartbeat and confirms the quotes in
  force. A failed poll records nothing, nor does a poll with no standing want
  on `live`. `records-a-datasets-liveness` is presented.
- **The declared delay** (contract v27, `declared_delay_ns`): 0 on both
  datasets, declared explicitly. TrueFX describes its rates as "live,
  indicative prices" and states no delay; `daily` is built from the same
  polls.
- **The bounded lake query is no longer faked.**
  `queries-the-lake-within-bounds` is about trades from contract v27, and
  the plugin records none, so it is not presented ("it records no trades")
  rather than mapped to the SDK's `lake_query`.
- **The suite's other v27 cases**: the rates cases not presented (no
  reference rate, curve or index level), and `reports-its-feed-delay` not
  presented, as ruling 518 says: core receives ReportLatency from contract
  v28.
- **The Datasets page fits one screen** at 375, 582 and 1280 px, checked
  in a browser, before the lake has asked anything too: TrueFX's line gives
  the history files' months as one span, first to last, however many files
  a person adds (`read_datasets` answers it as `history_span`, beside the
  full `history_months`), says "pairs resolved", and leaves out a count with
  nothing to say (no days built yet, nothing restated or unchanged).
- **e2e**: step 6 lists the datasets as the reader sees them: the live
  dataset's liveness recorded, and no delay declared on either; step 7 reads
  the new history line. The failure's logs under `.e2e/` are uploaded
  (`include-hidden-files`).
- **The pins**: open-meridian 0.32.2 and plugin-python:0.32.2 by tag; core
  v27's runtime and harness (a5da59a, merged as 6d346b3, chart 0.1.310) by
  tag and digest; `meridian` 0.1.52 in check.yaml.
- The README, docs/overview.md and the workflows' words about the pins,
  the liveness and the delay brought up to date.

## 0.2.0

On open-meridian 0.31.0, contract v26: the plugin moves from contract v22,
as ruled (174: TrueFX moves to v25 as a follow-up, and is re-pinned with
v26). What it records and shows is unchanged.

- **The whole declaration (contract v25).** `declaration.py` is all the
  version says about itself: its settings, catalogue and storage (moved to
  `declared.py`, which the pages and work import), its interface (its two
  pages and the tools their routes make) on a port fixed at 8000, no longer
  read from `TRUEFX_PAGE_PORT`, and `documentation="docs"`. `__main__`
  connects with it alone.
- **docs/**: overview, setup, pages, troubleshooting and terms, which a
  deployment shows on the plugin's Documentation tab, with the repository's
  own index; the Dockerfile copies them to `/plugin/docs`.
- **Suites.** Contract v23's outcome cases (and v26's event-group and flag
  cases, about outcomes) not presented: TrueFX lists no event contract.
  v26's `queries-the-lake-within-bounds` mapped as the SDK's data template
  maps it; the plugin itself asks the lake nothing. The every-role cases are
  the SDK's. `tests/test_version_declaration.py`: the declaration as the
  upload reads it.
- **e2e:** the harness holds each registration to the declaration printed
  from the image (the reader's too), and takes the harness down with
  `--profile runner`.
- **The pins**: open-meridian 0.31.0 and plugin-python:0.31.0 by tag; core
  v26's runtime and harness (17a13a2, merged as 648e25f, chart 0.1.308) by
  tag and digest; `meridian` 0.1.48 in check.yaml.

Earlier versions are described in the git history.
