# Splitting a problem into parts

A part is one job with an input and an output. Good parts can be tried alone and replaced alone.

## The usual kinds of part

Most problems are a chain of some of these. For each kind: what to check first, and wordings that search well in blockcat.

| Kind of part | Check first | Search wordings that work |
| --- | --- | --- |
| Get data in: a web page, an API, a file, a folder, a mailbox, a queue | Standard library file and URL handling; an official SDK for a named service | "http client", "html parser", "watch folder for changes", "read excel", "imap client", "s3 client" |
| Understand it: parse, extract, validate, convert | The standard library's `json`, `csv`, `datetime`, `re` | "extract text from pdf", "schema validation", "parse dates", "yaml parser", "markdown to html" |
| Keep it: a file, a database, a cache | A plain file or the bundled SQLite | "sqlite database", "postgresql driver", "orm", "redis client", "key value cache" |
| Decide or compute: this problem's own rules | Nothing. This is the part you write | Rarely a block. For heavy maths: "dataframe", "statistics", "linear algebra" |
| Send it out: email, chat message, file, report, chart, web page | Standard library email; the platform's own notifier | "send email", "slack client", "write excel", "pdf generation", "charts", "template engine" |
| Run it: on a schedule, on an event, as a server, as a command | cron, a systemd timer, a CI schedule, the framework already in the project | "web server framework", "task queue", "scheduler", "command line arguments" |
| Talk to a model or an agent | The provider's official SDK | "llm client", "mcp server" with `--lang mcp` |
| Watch it: logs, errors, metrics | Standard library logging | "structured logging", "error tracking", "metrics" |
| Settings and secrets | Environment variables | "env settings", "dotenv" |

Wording tips:

- Two to four words that name the job. "html parser", not "parse the prices out of the product pages".
- Give a second wording when the thing has two common names: "postgresql driver | postgres client", "xlsx writer | write excel".
- Name the thing, not the action alone. "email" finds validators and parsers; there is no short wording that separates sending from checking, so read what each result is.
- Use `--lang mcp` when the part is a capability an agent calls, not code you link.

## How big should a part be?

- If you cannot name its input and output, it is two parts.
- If it would take one line with a block, it is still a part. Small is fine.
- If two parts would always be filled by the same block, merge them.
- More than eight parts usually means the acceptance check is too ambitious for a first version. Cut to what the check needs and list the rest as "later".

## Worked examples

These show the shape of the reasoning. The ranks are from the 2026-12-09 snapshot; run the search yourself for current results.

### A: "Tell me each morning which of these products dropped in price" (Python)

Acceptance check: `python watch.py` reads the product list, prints one line per product whose price is lower than last time, and remembers today's prices.

| Part | General? | How it was filled |
| --- | --- | --- |
| Fetch each product page | general | catalog: an HTTP client with timeouts and retries |
| Pull the price out of the page | general | catalog: an HTML parser with CSS selectors |
| Remember the last price | general | standard library: `sqlite3`. The catalog's SQLite helpers ranked lower than the stdlib is good |
| Compare and decide what counts as a drop | specific | written here, with tests |
| Send the summary | general | standard library: `smtplib` and `email`. The catalog search returned validators and parsers, not senders |
| Run every morning | general | platform: cron, with the line to add in the README |

Two blocks, two standard library modules, one small file of own logic.

### B: "Turn a folder of PDF invoices into one spreadsheet" (Python)

Acceptance check: `python invoices.py ./invoices out.xlsx` writes one row per PDF with number, date and total.

| Part | General? | How it was filled |
| --- | --- | --- |
| Find the PDFs | general | standard library: `pathlib` |
| Get the text out of a PDF | general | catalog: a PDF text extraction library. Check the license here; one strong candidate is not open source |
| Find number, date and total in the text | specific | written here: the rules depend on these invoices. Dates go through a date parsing block if the formats vary |
| Write the spreadsheet | general | catalog: an XLSX writer |
| Report files that could not be read | specific | written here |

Know-how check: none missing. If the user had wanted a formatted report as a Word file, that is craft, not a component: use `skill-scout`.

### C: "A small service that shortens URLs" (Node)

Acceptance check: `curl -X POST /links -d '{"url": ...}'` returns a short code, and `GET /<code>` redirects.

| Part | General? | How it was filled |
| --- | --- | --- |
| Serve HTTP | general | catalog: a web server framework. The problem has a framework's shape |
| Validate the request body | general | standard library: the runtime's URL parser answers "is this an http or https URL". A schema validation block earns its place once the body has more than a field or two |
| Make a short code | general | standard library: random bytes from the runtime's crypto module. A short-id block if the codes need a custom alphabet |
| Store code to URL | general | platform or catalog: the runtime's built-in SQLite if it has one, else a SQLite driver |
| Limit abuse | general | catalog: a rate limiter that fits the chosen framework |
| Redirect and count | specific | written here |

Order matters: the framework is chosen first because the rate limiter must fit it. Two blocks, three standard-library choices: the same problem at a larger size (accounts, analytics, many fields) would tip validation and ids over to blocks.
