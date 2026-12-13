"""Capability taxonomy: what a block does, independent of its ecosystem.

Each capability has an id (domain.name), a label, a one-line description and
match terms. Terms are regular-expression fragments matched on word boundaries
against a block's name, keywords and description (and against an agent's query).
The same rules classify blocks and queries, so a query like "http client with
retries" lands on the same capabilities as the blocks that serve it.
"""
import re

# id: (label, description, [terms])
CAPABILITIES = {
    # networking / web
    "net.http-client": ("HTTP client", "Make HTTP requests to other services",
        [r"http client", r"http requests?", r"rest client", r"fetch api", r"fetch polyfill", r"http library",
         r"requests? library", r"axios", r"httpx", r"urllib3?", r"aiohttp", r"reqwest", r"hyper client",
         r"guzzle", r"faraday", r"httparty", r"got", r"undici", r"ky", r"superagent", r"node-fetch", r"curl",
         r"http/?2 client", r"user agent", r"make requests"]),
    "net.retry-resilience": ("Retries and resilience", "Retry, backoff, circuit breakers, timeouts",
        [r"retry", r"retries", r"retrying", r"backoff", r"circuit ?breaker", r"resilien\w+", r"fault toleran\w+",
         r"tenacity", r"stamina", r"exponential backoff", r"bulkhead"]),
    "net.rate-limit": ("Rate limiting", "Throttle requests or calls",
        [r"rate ?limit\w*", r"throttl\w+", r"token bucket", r"leaky bucket", r"debounce"]),
    "net.websocket-realtime": ("WebSockets and realtime", "WebSocket, SSE, realtime messaging",
        [r"websockets?", r"socket\.?io", r"server[- ]sent events", r"\bsse\b", r"realtime", r"real-time", r"\bws\b"]),
    "net.url-dns-network": ("URLs and low-level networking", "URL parsing, DNS, IP, TCP/UDP sockets",
        [r"url pars\w+", r"\burls?\b", r"\bdns\b", r"ip address\w*", r"\btcp\b", r"\budp\b", r"sockets?", r"proxy",
         r"query ?string", r"\bcidr\b", r"networking"]),
    "web.server-framework": ("Web server framework", "Build HTTP servers and web apps",
        [r"web framework", r"web application framework", r"http server", r"web server", r"express", r"fastapi", r"flask",
         r"django", r"rails", r"sinatra", r"laravel", r"symfony", r"koa", r"hapi", r"fastify", r"nestjs", r"axum",
         r"actix", r"rocket", r"\bgin\b", r"echo framework", r"fiber", r"starlette", r"tornado", r"sanic", r"hono",
         r"middleware", r"routing", r"router", r"asgi", r"wsgi", r"rack", r"slim framework", r"server framework"]),
    "web.frontend-framework": ("Frontend framework", "UI frameworks and SSR/SSG meta-frameworks",
        [r"react", r"vue(\.?js)?", r"svelte", r"angular", r"solid ?js", r"preact", r"next\.?js", r"nuxt", r"remix",
         r"astro", r"qwik", r"lit", r"web components?", r"frontend framework", r"ui framework", r"virtual dom", r"\bjsx\b",
         r"hooks?", r"single[- ]page"]),
    "web.ui-components": ("UI components", "Component libraries, design systems, widgets",
        [r"ui components?", r"component library", r"design system", r"components? for react", r"react components?",
         r"vue components?", r"buttons?", r"modal", r"dialog", r"dropdown", r"date ?picker", r"carousel", r"tooltip",
         r"icons?", r"widgets?", r"headless ui", r"accessible components?", r"data ?grid", r"tables? component",
         r"rich text editor", r"wysiwyg", r"\beditor\b"]),
    "web.css-styling": ("CSS and styling", "CSS tooling, preprocessors, CSS-in-JS, utility CSS",
        [r"\bcss\b", r"postcss", r"tailwind\w*", r"sass", r"scss", r"less", r"styled", r"stylesheets?", r"css-in-js",
         r"emotion", r"stylelint", r"autoprefixer", r"themes?", r"theming"]),
    "web.state-management": ("State management", "Client state stores and data fetching caches",
        [r"state management", r"\bstore\b", r"redux", r"zustand", r"mobx", r"pinia", r"vuex", r"jotai", r"recoil",
         r"react query", r"tanstack query", r"\bswr\b", r"signals?", r"observables?", r"reactive"]),
    "api.graphql": ("GraphQL", "GraphQL servers, clients and tooling", [r"graphql", r"apollo", r"relay"]),
    "api.rpc": ("RPC and IDL", "gRPC, protobuf, Thrift, Avro, tRPC, JSON-RPC",
        [r"grpc", r"protobuf", r"protocol buffers", r"thrift", r"\bavro\b", r"trpc", r"json-?rpc", r"\brpc\b",
         r"capn ?proto", r"flatbuffers"]),
    "api.openapi": ("OpenAPI and API specs", "OpenAPI/Swagger specs, codegen, docs",
        [r"openapi", r"swagger", r"api specification", r"api docs?", r"api documentation", r"json:api", r"api client generat\w+"]),
    # data
    "data.validation-schema": ("Validation and schemas", "Validate data against schemas or rules",
        [r"validat\w+", r"schemas?", r"json schema", r"zod", r"yup", r"joi", r"ajv", r"pydantic", r"marshmallow",
         r"typebox", r"valibot", r"type guards?", r"runtime type", r"cerberus", r"assert\w*"]),
    "data.serialization": ("Serialization and formats", "Parse and write JSON, YAML, TOML, CSV, XML, MessagePack",
        [r"json", r"yaml", r"toml", r"\bcsv\b", r"\bxml\b", r"msgpack", r"messagepack", r"serializ\w+", r"deserializ\w+",
         r"\bserde\b", r"\bini\b", r"\bbson\b", r"cbor", r"endian\w*", r"binary (data|format|encoding|serialization)", r"asn\.?1", r"protobuf", r"pickle", r"marshal\w*", r"encoding", r"decod\w+", r"base64"]),
    "data.database-driver": ("Database drivers", "Clients for SQL and NoSQL databases",
        [r"postgres\w*", r"\bpg\b", r"mysql", r"mariadb", r"sqlite", r"mongo\w*", r"redis", r"cassandra", r"dynamodb",
         r"database drivers?", r"database clients?", r"db drivers?", r"clickhouse", r"elasticsearch", r"opensearch",
         r"oracle database", r"sql server", r"mssql", r"couchdb", r"neo4j", r"snowflake", r"bigquery", r"duckdb",
         r"\bodbc\b", r"\bjdbc\b", r"libpq", r"database connector", r"connection pool\w*"]),
    "data.orm-query": ("ORM and query builders", "Map objects to tables, build SQL, migrations",
        [r"\borm\b", r"object[- ]relational", r"query builder", r"sqlalchemy", r"prisma", r"typeorm", r"sequelize",
         r"drizzle", r"knex", r"active ?record", r"doctrine", r"eloquent", r"diesel", r"sqlx", r"gorm", r"migrations?",
         r"\bsql\b", r"sql parser", r"activerecord"]),
    "data.cache": ("Caching", "In-memory and distributed caches, memoization",
        [r"cach\w+", r"\blru\b", r"memoiz\w+", r"memcache\w*", r"ttl"]),
    "data.dataframe-analytics": ("Dataframes and analytics", "Tabular data processing and columnar formats",
        [r"dataframes?", r"pandas", r"polars", r"arrow", r"parquet", r"data analysis", r"tabular", r"columnar",
         r"data ?frames?", r"spark", r"datafusion", r"etl", r"data pipelines?", r"dask"]),
    "data.search-index": ("Search engines", "Full-text and fuzzy search",
        [r"full[- ]text search", r"search engine", r"fuzzy search", r"search index", r"lucene", r"meilisearch", r"typesense",
         r"tantivy", r"fuse\.?js", r"\bsearch\b"]),
    "data.vector-embeddings": ("Vector search and embeddings", "Vector databases and embedding stores",
        [r"vector (database|store|search|db)", r"embeddings?", r"similarity search", r"faiss", r"pinecone", r"qdrant",
         r"weaviate", r"chroma\w*", r"pgvector", r"milvus", r"\bann\b", r"nearest neighbou?r"]),
    "data.queue-messaging": ("Queues and messaging", "Message brokers, pub/sub, event streaming",
        [r"queues?", r"message (broker|queue|bus)", r"kafka", r"rabbitmq", r"amqp", r"pub/?sub", r"nats", r"\bsqs\b",
         r"event bus", r"event streaming", r"mqtt", r"zeromq", r"\bzmq\b", r"streams?"]),
    "data.background-jobs": ("Background jobs and scheduling", "Job queues, workers, cron, task scheduling",
        [r"background (jobs?|processing|tasks?)", r"job queue", r"task queue", r"workers?", r"celery", r"sidekiq",
         r"resque", r"bullmq", r"\bbull\b", r"cron\w*", r"schedul\w+", r"delayed jobs?", r"workflows? engine", r"temporal",
         r"airflow", r"rq\b"]),
    "data.storage-files": ("Object storage and uploads", "S3/blob storage, file uploads, storage abstraction",
        [r"\bs3\b", r"object storage", r"blob storage", r"file uploads?", r"uploads?", r"storage", r"gcs", r"minio",
         r"filesystem abstraction", r"multipart"]),
    "data.compression-archives": ("Compression and archives", "gzip, zstd, zip, tar",
        [r"compress\w*", r"decompress\w*", r"gzip", r"zlib", r"zstd", r"brotli", r"\blz4\b", r"bzip2", r"\bxz\b",
         r"\bzip\b", r"\btar\b", r"archives?", r"deflate", r"snappy"]),
    # text
    "text.markdown-docs": ("Markdown and docs", "Markdown parsing/rendering and documentation generators",
        [r"markdown", r"mdx", r"commonmark", r"remark", r"rehype", r"documentation generator", r"static site", r"sphinx",
         r"mkdocs", r"jsdoc", r"typedoc", r"docs site", r"restructuredtext", r"asciidoc"]),
    "text.templating": ("Templating", "Template engines and text rendering",
        [r"templat\w+", r"jinja\w*", r"handlebars", r"mustache", r"\bejs\b", r"pug", r"liquid", r"erb", r"twig", r"nunjucks"]),
    "text.parsing": ("Parsers and ASTs", "Parser generators, lexers, ASTs, code analysis",
        [r"parser generator", r"parser combinators?", r"\bparsers?\b", r"\bparsing\b", r"lexers?", r"tokeniz\w+", r"\bast\b",
         r"abstract syntax tree", r"grammar", r"\bpeg\b", r"tree-?sitter", r"babel parser", r"code analysis"]),
    "text.strings-unicode": ("Strings and Unicode", "String manipulation, Unicode, case, slugs, diffing",
        [r"strings?", r"unicode", r"utf-?8", r"slug\w*", r"camel ?case", r"case conversion", r"pluraliz\w+", r"\bdiff\w*",
         r"levenshtein", r"fuzzy (matching|string)", r"string similarity", r"text processing", r"word wrap", r"emoji",
         r"chardet", r"charset", r"regex\w*", r"regular expressions?"]),
    "text.i18n": ("Internationalization", "Translation, locales, pluralization",
        [r"i18n", r"internationali[sz]ation", r"locali[sz]ation", r"l10n", r"translations?", r"locales?", r"gettext",
         r"\bicu\b"]),
    "text.nlp": ("Natural language processing", "Tokenizers, NLP pipelines, language detection",
        [r"natural language", r"\bnlp\b", r"spacy", r"nltk", r"language detection", r"sentiment", r"stemm\w+", r"tokenizers?"]),
    "time.date-time": ("Dates and times", "Parse, format and compute dates, times, time zones",
        [r"dates?", r"times?", r"datetime", r"timezones?", r"time zones?", r"moment", r"dayjs", r"date-fns", r"luxon",
         r"chrono", r"calendar", r"duration", r"timestamps?", r"tzdata", r"pytz", r"arrow", r"temporal"]),
    # security
    "sec.auth": ("Authentication and authorization", "Login, OAuth/OIDC, JWT, sessions, permissions",
        [r"auth\w*", r"oauth\s?2?", r"openid", r"\boidc\b", r"\bjwt\b", r"json web tokens?", r"\bjose\b", r"\bsaml\b",
         r"login", r"sign[- ]?in", r"sessions?", r"passport", r"permissions?", r"\brbac\b", r"access control", r"\bsso\b",
         r"identity", r"passwords?", r"2fa", r"\btotp\b", r"webauthn", r"passkeys?", r"bcrypt", r"argon2"]),
    "sec.crypto": ("Cryptography and hashing", "Encryption, signatures, hashes, TLS, random",
        [r"crypto\w*", r"encrypt\w*", r"decrypt\w*", r"hash\w*", r"sha-?\d+", r"\bmd5\b", r"hmac", r"signatures?",
         r"\btls\b", r"\bssl\b", r"x\.?509", r"certificates?", r"\baes\b", r"\brsa\b", r"ed25519", r"secp256k1", r"cipher",
         r"random", r"nacl", r"sodium", r"openssl", r"rustls", r"keccak", r"blake\d"]),
    "sec.security-scanning": ("Security scanning", "Vulnerability scanning, sanitizing, SAST, secrets detection",
        [r"vulnerabilit\w+", r"security (scanner|scanning|audit|linter)", r"sanitiz\w+", r"\bxss\b", r"\bcsrf\b",
         r"secrets? detection", r"\bsast\b", r"\bcve\b", r"helmet", r"\bcors\b", r"content security policy"]),
    "config.env-settings": ("Configuration and env", "Config files, env vars, settings, feature flags",
        [r"config\w*", r"settings", r"dotenv", r"\.env", r"environment variables?", r"env vars?", r"feature flags?",
         r"feature toggles?"]),
    # CLI
    "cli.args": ("CLI argument parsing", "Parse command-line arguments and build CLI apps",
        [r"command[- ]line (argument|option|interface|parser|apps?|parsing|tool)s?", r"\bcli\b", r"arguments? pars\w+",
         r"argv", r"argparse", r"click", r"typer", r"clap", r"cobra", r"commander", r"yargs", r"getopt\w*", r"options? pars\w+",
         r"subcommands?", r"\bflags\b", r"thor"]),
    "cli.terminal-ui": ("Terminal UI and output", "Colors, spinners, progress bars, prompts, TUIs",
        [r"terminal", r"\bansi\b", r"colou?rs?", r"colou?ri[sz]\w+", r"spinners?", r"progress ?bars?", r"\bprompts?\b",
         r"interactive", r"\btui\b", r"console", r"tty", r"chalk", r"\brich\b", r"curses", r"readline", r"shell completion",
         r"pretty print\w*", r"tables?"]),
    # observability
    "obs.logging": ("Logging", "Structured and leveled logging",
        [r"log", r"logs", r"logger", r"logging", r"structured logging", r"log levels?", r"winston", r"pino", r"bunyan",
         r"loguru", r"zap", r"zerolog", r"logrus", r"monolog", r"tracing-subscriber", r"syslog"]),
    "obs.telemetry": ("Metrics, tracing and errors", "OpenTelemetry, metrics, tracing, APM, error reporting",
        [r"opentelemetry", r"telemetry", r"tracing", r"traces?", r"metrics", r"prometheus", r"statsd", r"\bapm\b",
         r"instrumentation", r"monitoring", r"sentry", r"error (tracking|reporting|monitoring)", r"datadog",
         r"observability", r"profil(ing|er)", r"spans?", r"newrelic", r"new relic", r"otel"]),
    # testing & dev tooling
    "test.framework": ("Test frameworks", "Test runners, assertion libraries, coverage",
        [r"test(s|ing)? framework", r"test runner", r"unit test\w*", r"testing", r"tests?", r"assertions?", r"jest",
         r"vitest", r"mocha", r"jasmine", r"pytest", r"rspec", r"minitest", r"phpunit", r"pest", r"\bbdd\b", r"\btdd\b",
         r"coverage", r"snapshot testing", r"property[- ]based", r"hypothesis", r"benchmark\w*", r"karma", r"ava"]),
    "test.mocking-fixtures": ("Mocks and fixtures", "Mocks, stubs, fakes, test data, HTTP mocking",
        [r"mock\w*", r"stubbing", r"\bfakes?\b", r"fake data", r"faker", r"fixtures?", r"test data", r"spies", r"sinon",
         r"nock", r"\bmsw\b", r"factory_?bot", r"vcr", r"responses", r"freezegun", r"time travel"]),
    "test.browser-automation": ("Browser automation and E2E", "Headless browsers, E2E tests, scraping drivers",
        [r"browser automation", r"headless (browser|chrome)", r"playwright", r"puppeteer", r"selenium", r"webdriver",
         r"cypress", r"\be2e\b", r"end[- ]to[- ]end", r"chrome devtools", r"capybara", r"browsers?"]),
    "dev.lint-format": ("Linters and formatters", "Lint, format, static analysis, code style",
        [r"lint\w*", r"eslint", r"prettier", r"formatt?er", r"code style", r"static analysis", r"rubocop", r"ruff",
         r"flake8", r"pylint", r"black", r"clippy", r"rustfmt", r"php-?cs", r"phpstan", r"psalm", r"biome", r"code quality"]),
    "dev.build-bundle": ("Build, bundle and compile", "Bundlers, transpilers, compilers, build tools",
        [r"bundl\w+", r"webpack", r"vite", r"rollup", r"esbuild", r"\bswc\b", r"babel", r"transpil\w+", r"compil\w+",
         r"build tool", r"build system", r"minif\w+", r"\buglify", r"terser", r"source ?maps?", r"loaders?", r"parcel",
         r"turbopack", r"rspack", r"code ?gen\w*", r"preprocessor", r"setuptools", r"wheel", r"build backend",
         r"cmake", r"\bmake\b"]),
    "dev.types": ("Type checking and typing", "Type checkers, type stubs, typing helpers",
        [r"type ?check\w*", r"type stubs?", r"typings?", r"typescript", r"mypy", r"type hints?", r"type definitions?",
         r"static types?", r"pyright", r"types for"]),
    "dev.packaging-release": ("Packaging, versioning and release", "Package managers, monorepos, semver, release automation",
        [r"package manager", r"monorepo", r"semver", r"semantic versioning", r"versions?", r"changelog", r"release",
         r"publish\w*", r"dependency management", r"lockfile", r"workspaces?", r"pip", r"virtual ?env\w*", r"virtual (python )?environments?", r"venv", r"poetry", r"npm", r"yarn",
         r"pnpm", r"bundler", r"composer", r"cargo"]),
    "dev.git-vcs": ("Git and version control", "Git operations, hooks, diffs of repos",
        [r"\bgit\b", r"github", r"gitlab", r"git hooks?", r"husky", r"pre-commit", r"version control", r"libgit2",
         r"commits?"]),
    # runtime utilities
    "util.async-concurrency": ("Async and concurrency", "Promises, async runtimes, pools, parallelism",
        [r"async\w*", r"await", r"promises?", r"concurren\w+", r"parallel\w*", r"threads?", r"thread ?pool", r"event loop",
         r"futures?", r"tokio", r"asyncio", r"trio", r"anyio", r"gevent", r"coroutines?", r"semaphores?", r"mutex",
         r"locks?", r"channels?", r"actors?", r"p-limit", r"p-queue", r"rayon"]),
    "util.fs-paths": ("Files, paths and globs", "Filesystem helpers, globbing, file watching, temp files",
        [r"file ?system", r"\bfs\b", r"files?", r"paths?", r"glob\w*", r"directory", r"directories", r"watch\w*",
         r"chokidar", r"temp(orary)? files?", r"mkdir", r"rimraf", r"copy files?", r"walkdir", r"mime ?types?"]),
    "util.process-shell": ("Processes and shell", "Spawn processes, shell commands, signals",
        [r"child process\w*", r"subprocess", r"spawn", r"\bexec\b", r"shell", r"process\w*", r"signals?", r"daemon",
         r"pid", r"execa", r"cross-spawn", r"sh\b"]),
    "util.ids": ("IDs and UUIDs", "UUIDs, ULIDs, nanoids, short ids",
        [r"uuids?", r"ulids?", r"nanoid", r"unique ids?", r"identifiers?", r"guid", r"snowflake id", r"short ?ids?", r"cuid"]),
    "util.functional-collections": ("Utility and collections", "General utility belts, collections, deep merge/clone",
        [r"utilit(y|ies)", r"lodash", r"underscore", r"ramda", r"collections?", r"deep (merge|clone|equal)", r"immutable",
         r"functional programming", r"iterators?", r"itertools", r"data structures?", r"helpers?", r"polyfills?"]),
    "util.errors": ("Errors and exceptions", "Error types, error handling, stack traces",
        [r"error handling", r"errors?", r"exceptions?", r"stack ?traces?", r"panics?", r"anyhow", r"thiserror", r"traceback"]),
    "dev.metaprogramming": ("Macros and metaprogramming", "Derive/proc macros, decorators, reflection",
        [r"derive macros?", r"proc[- ]macros?", r"procedural macros?", r"macros?", r"decorators?", r"metaprogramming",
         r"reflection", r"introspection", r"\bderive\b"]),
    "util.dependency-injection": ("Dependency injection and plugins", "DI containers, plugin systems, events",
        [r"dependency injection", r"\bioc\b", r"inversion of control", r"di container", r"plugin system", r"event emitter",
         r"events?", r"hooks system", r"pluggy"]),
    "math.numeric-science": ("Math and scientific computing", "Numerics, linear algebra, stats, big numbers",
        [r"\bmath\w*", r"numeric\w*", r"numpy", r"scipy", r"linear algebra", r"matri(x|ces)", r"statistic\w*", r"decimal",
         r"big ?(int|num|number|decimal)", r"arbitrary precision", r"scientific", r"ndarray", r"\bfft\b", r"optimization",
         r"symbolic", r"units?"]),
    "viz.charts": ("Charts and visualization", "Charts, plots, graphs, diagrams",
        [r"charts?", r"chart\.?js", r"plot\w*", r"visuali[sz]ation", r"graphs?", r"diagrams?", r"d3", r"matplotlib",
         r"plotly", r"echarts", r"mermaid", r"graphviz", r"dashboards?"]),
    "media.image": ("Images", "Image processing, resizing, formats, OCR",
        [r"images?", r"\bpng\b", r"jpe?g", r"\bgif\b", r"webp", r"avif", r"\bsvg\b", r"resiz\w+", r"thumbnails?",
         r"pillow", r"sharp", r"imagemagick", r"\bocr\b", r"exif", r"pixels?", r"photos?", r"canvas", r"qr ?codes?",
         r"barcodes?"]),
    "media.audio-video": ("Audio and video", "Audio/video processing, codecs, streaming, speech",
        [r"audio", r"video", r"ffmpeg", r"codecs?", r"\bmp3\b", r"\bmp4\b", r"sound", r"speech", r"text[- ]to[- ]speech",
         r"\btts\b", r"transcri\w+", r"media", r"streaming", r"webrtc", r"music"]),
    "doc.office-pdf": ("PDF and office documents", "Create or read PDF, Word, Excel, PowerPoint",
        [r"\bpdfs?\b", r"excel", r"xlsx?", r"spreadsheets?", r"docx", r"word documents?", r"pptx", r"powerpoint", r"office",
         r"openpyxl", r"reportlab", r"ods", r"epub"]),
    "doc.html-scraping": ("HTML, DOM and scraping", "Parse HTML/DOM, scrape and crawl web pages",
        [r"\bhtml\b", r"\bdom\b", r"scrap\w+", r"crawl\w*", r"spiders?", r"beautiful ?soup", r"cheerio", r"jsdom", r"lxml",
         r"nokogiri", r"html parser", r"css selectors?", r"xpath", r"web scraping", r"readability"]),
    "geo.geospatial": ("Geospatial", "Maps, coordinates, GIS, geocoding",
        [r"geo\w*", r"\bgis\b", r"maps?", r"mapping", r"coordinates?", r"latitude", r"longitude", r"shapely", r"leaflet",
         r"mapbox", r"geojson", r"spatial", r"projections?"]),
    "comm.email": ("Email", "Send, parse or validate email",
        [r"e-?mails?", r"\bsmtp\b", r"\bimap\b", r"mailers?", r"\bmail\b", r"nodemailer", r"sendgrid", r"mailgun", r"\bmime\b"]),
    "comm.messaging-notify": ("Chat, SMS and notifications", "Slack, Discord, Telegram, SMS, push notifications",
        [r"slack", r"discord", r"telegram", r"\bsms\b", r"twilio", r"push notifications?", r"notifications?", r"whatsapp",
         r"chat ?bots?", r"\bbots?\b", r"matrix", r"teams"]),
    "pay.payments": ("Payments and billing", "Payment gateways, billing, money",
        [r"payments?", r"stripe", r"paypal", r"billing", r"checkout", r"invoices?", r"money", r"currenc\w+", r"braintree",
         r"subscriptions?"]),
    # ML / AI
    "ml.machine-learning": ("Machine learning", "Training and running ML models, tensors, datasets",
        [r"machine learning", r"deep learning", r"neural net\w*", r"tensors?", r"pytorch", r"\btorch\b", r"tensorflow",
         r"keras", r"jax", r"scikit", r"sklearn", r"xgboost", r"lightgbm", r"onnx", r"models?", r"inference", r"training",
         r"datasets?", r"transformers?", r"computer vision", r"\bml\b", r"gpu", r"cuda"]),
    "ai.llm-client": ("LLM APIs and SDKs", "Call LLM providers (OpenAI, Anthropic, Gemini, local models)",
        [r"\bllms?\b", r"large language models?", r"openai", r"anthropic", r"claude", r"\bgpt\w*", r"gemini", r"mistral",
         r"ollama", r"bedrock", r"vertex ?ai", r"chat completions?", r"litellm", r"generative ai", r"genai", r"\bai sdk\b",
         r"prompts?", r"\bai\b"]),
    "ai.agents-rag": ("Agent frameworks and RAG", "Agent orchestration, tool use, retrieval-augmented generation",
        [r"agents?", r"agentic", r"langchain", r"llama-?index", r"\brag\b", r"retrieval[- ]augmented", r"crewai", r"autogen",
         r"tool (use|calling)", r"function calling", r"multi-agent", r"orchestrat\w+", r"langgraph", r"dspy", r"evals?"]),
    "ai.mcp": ("Model Context Protocol", "MCP servers, clients and SDKs",
        [r"\bmcp\b", r"model context protocol", r"mcp server", r"mcp client"]),
    # cloud & infra
    "cloud.aws": ("AWS SDKs and tools", "Amazon Web Services clients", [r"\baws\b", r"amazon web services", r"boto\w*", r"amazon", r"lambda", r"\bcdk\b"]),
    "cloud.gcp": ("Google Cloud SDKs", "Google Cloud / Firebase clients", [r"google cloud", r"\bgcp\b", r"firebase", r"firestore", r"bigquery", r"google api", r"googleapis"]),
    "cloud.azure": ("Azure SDKs", "Microsoft Azure clients", [r"azure", r"microsoft graph", r"\bmsal\b"]),
    "cloud.other-saas": ("Other SaaS APIs", "Clients for other hosted services", [r"\bsdk\b", r"api client", r"api wrapper", r"client library", r"official (sdk|client)"]),
    "infra.containers-k8s": ("Containers and Kubernetes", "Docker, Kubernetes, Helm clients and tools",
        [r"docker\w*", r"containers?", r"kubernetes", r"\bk8s\b", r"helm", r"\boci\b", r"podman", r"kubectl"]),
    "infra.iac-deploy": ("Infrastructure as code and deploy", "Terraform, CDK, Pulumi, Ansible, CI/CD, serverless",
        [r"terraform", r"pulumi", r"infrastructure as code", r"\biac\b", r"ansible", r"cloudformation", r"serverless",
         r"deploy\w*", r"\bci\b", r"ci/cd", r"github actions?", r"provision\w*"]),
    # platform
    "sys.native-ffi": ("Native bindings and system", "FFI, native addons, OS/system info, hardware",
        [r"\bffi\b", r"native (bindings?|addons?|modules?)", r"bindings?", r"napi", r"node-gyp", r"wasm", r"webassembly",
         r"\bos\b", r"operating system", r"system information", r"\bcpu\b", r"memory allocator", r"allocat\w+",
         r"\busb\b", r"serial port", r"bluetooth", r"embedded", r"no_std", r"hardware"]),
    "mobile.cross-platform": ("Mobile and desktop apps", "React Native, Expo, Flutter, Electron, Tauri",
        [r"react native", r"expo", r"\bios\b", r"android", r"mobile", r"electron", r"tauri", r"desktop app\w*", r"capacitor",
         r"cordova", r"flutter"]),
    # services (container images)
    "svc.database-server": ("Database server image", "Runnable database servers",
        [r"database server", r"relational database", r"(postgres\w*|mysql|mariadb|mongo\w*|redis|cassandra|couchdb|clickhouse|elasticsearch|opensearch|neo4j|influxdb|valkey) (server|image|database)",
         r"object-relational database", r"nosql database", r"key-value store", r"document database", r"time series database"]),
    "svc.web-proxy": ("Web server / proxy image", "Reverse proxies, load balancers, web servers",
        [r"reverse proxy", r"load balancer", r"nginx", r"apache httpd", r"\bhttpd\b", r"traefik", r"haproxy", r"envoy",
         r"caddy", r"ingress", r"api gateway"]),
    "svc.base-runtime": ("Base and runtime image", "OS base images and language runtimes",
        [r"base image", r"official (build|image)", r"distroless", r"alpine", r"debian", r"ubuntu", r"busybox", r"runtime image",
         r"linux distribution"]),
}

ECOSYSTEM_LANG = {
    "npm": "javascript", "PyPI": "python", "crates.io": "rust", "Packagist": "php", "RubyGems": "ruby",
    "Go": "go", "Docker Hub": "container", "MCP registry": "mcp",
}

# words in a query that name a language or ecosystem
LANG_WORDS = {
    "python": "python", "py": "python", "pypi": "python", "django": None, "flask": None,
    "javascript": "javascript", "js": "javascript", "node": "javascript", "nodejs": "javascript", "node.js": "javascript",
    "typescript": "javascript", "ts": "javascript", "npm": "javascript", "deno": "javascript", "bun": "javascript",
    "react": None, "rust": "rust", "cargo": "rust", "crate": "rust", "go": "go", "golang": "go",
    "php": "php", "composer": "php", "laravel": None, "ruby": "ruby", "gem": "ruby", "rails": None,
    "docker": "container", "container": "container", "image": None,
}
# frameworks that imply a language when no language word is present
FRAMEWORK_LANG = {"django": "python", "flask": "python", "fastapi": "python", "react": "javascript",
                  "express": "javascript", "vue": "javascript", "next.js": "javascript", "nextjs": "javascript",
                  "laravel": "php", "symfony": "php", "rails": "ruby", "sinatra": "ruby", "axum": "rust",
                  "tokio": "rust", "gin": "go"}

_compiled = None


def _compile():
    global _compiled
    if _compiled is None:
        _compiled = {cid: re.compile(r"(?<![\w-])(?:" + "|".join(terms) + r")(?![\w])", re.I)
                     for cid, (_, _, terms) in CAPABILITIES.items()}
    return _compiled


def norm_name(name):
    """Split a package name into words: '@aws-sdk/client-s3' -> 'aws sdk client s3'."""
    n = re.sub(r"([a-z])([A-Z])", r"\1 \2", name or "")
    return re.sub(r"[@/_.:\-]+", " ", n).lower().strip()


def classify(name="", keywords="", description="", weights=(3.0, 2.0, 1.5), min_score=1.5, max_caps=3):
    """Return [(capability_id, score)] for a block or a query, best first."""
    pats = _compile()
    fields = (norm_name(name), (keywords or "").lower(), (description or "").lower())
    scores = {}
    for cid, pat in pats.items():
        s = 0.0
        for text, w in zip(fields, weights):
            if text:
                hits = {m.group(0).lower() for m in pat.finditer(text)}
                if hits:
                    s += w * (1 + 0.25 * (len(hits) - 1))
        if s:
            scores[cid] = s
    if not scores:
        return []
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    top = ranked[0][1]
    return [(c, round(s, 2)) for c, s in ranked if s >= max(min_score, 0.5 * top)][:max_caps]


def taxonomy_table():
    return [{"id": cid, "label": l, "description": d} for cid, (l, d, _) in CAPABILITIES.items()]
