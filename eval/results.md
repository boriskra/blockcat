# Ranking eval

| set | tasks | hit@1 | hit@3 | MRR@10 |
|---|---|---|---|---|
| holdout | 10 | 8/10 | 9/10 | 0.850 |
| holdout (answerable) | 9 | 8/9 | 9/9 | 0.944 |
| tuning | 20 | 12/20 | 17/20 | 0.725 |
| tuning (answerable) | 19 | 12/19 | 17/19 | 0.763 |

Answerable = at least one pre-written good answer is in this catalog build (container-image tasks are not answerable in the public build, which leaves out Docker Hub).

| set | task | first good at | top 3 | good blocks in catalog |
|---|---|---|---|---|
| tuning | need an HTTP client with retries in Python | 1 | `pkg:pypi/httpx-retries`, `pkg:pypi/httpx`, `pkg:pypi/httpcore2` | 7/8 |
| tuning | validate JSON request bodies against a schema in TypeScript | 2 | `pkg:npm/%40scalar/json-schema-validator`, `pkg:npm/%40sinclair/typebox`, `pkg:npm/%40cfworker/json-schema` | 6/10 |
| tuning | parse command line arguments in Rust | 1 | `pkg:cargo/clap`, `pkg:cargo/lexopt`, `pkg:cargo/sea-orm-cli` | 3/6 |
| tuning | structured logging library for a Go service | 2 | `pkg:golang/github.com/phuslu/log`, `pkg:golang/github.com/rs/zerolog`, `pkg:golang/github.com/lmittmann/tint` | 1/5 |
| tuning | PostgreSQL driver for Node.js | 1 | `pkg:npm/postgres`, `pkg:npm/%40slonik/pg-driver`, `pkg:npm/pg-boss` | 5/5 |
| tuning | rate limiting middleware for Express | 1 | `pkg:npm/express-rate-limit`, `pkg:npm/hono-rate-limiter`, `pkg:npm/express-slow-down` | 3/5 |
| tuning | generate PDF documents in Python | 1 | `pkg:pypi/pymupdf`, `pkg:pypi/fpdf2`, `pkg:pypi/pydyf` | 6/8 |
| tuning | resize and convert images in Node | 3 | `pkg:npm/%40imagemagick/magick-wasm`, `pkg:npm/%40napi-rs/image`, `pkg:npm/sharp` | 2/4 |
| tuning | send email over SMTP from Ruby | 1 | `pkg:gem/net-smtp`, `pkg:gem/actionmailer`, `pkg:gem/devise_invitable` | 3/4 |
| tuning | background job processing for Rails | 2 | `pkg:gem/rails`, `pkg:gem/resque`, `pkg:gem/rails-html-sanitizer` | 5/7 |
| tuning | Redis server container image | miss |  | 0/6 |
| tuning | MCP server for browser automation | 6 | `mcp:io.github.gAI-ventures/pilotfish`, `mcp:io.browserless/mcp`, `pkg:pypi/mcp` | 2/7 |
| tuning | JWT authentication in PHP | 1 | `pkg:composer/tymon/jwt-auth`, `pkg:composer/lexik/jwt-authentication-bundle`, `pkg:composer/firebase/php-jwt` | 5/6 |
| tuning | date parsing and time zone handling in JavaScript | 1 | `pkg:npm/moment-timezone`, `pkg:npm/date-and-time`, `pkg:npm/moment` | 4/10 |
| tuning | call Anthropic Claude models from Python | 1 | `pkg:pypi/anthropic`, `pkg:pypi/langchain-anthropic`, `pkg:pypi/claude-agent-sdk` | 4/4 |
| tuning | add OpenTelemetry tracing to a Python web app | miss | `pkg:pypi/opentelemetry-exporter-gcp-trace`, `pkg:pypi/opentelemetry-exporter-otlp-proto-http`, `pkg:pypi/opentelemetry-resource-detector-azure` | 3/10 |
| tuning | dataframe library for Rust | 1 | `pkg:cargo/polars`, `pkg:cargo/datafusion-common`, `pkg:cargo/arrow-schema` | 4/4 |
| tuning | unit testing framework for PHP | 1 | `pkg:composer/phpunit/phpunit`, `pkg:composer/typo3/testing-framework`, `pkg:composer/pestphp/pest` | 3/3 |
| tuning | YAML parsing in Rust | 2 | `pkg:cargo/saphyr-parser`, `pkg:cargo/yaml-rust2`, `pkg:cargo/granit-parser` | 3/7 |
| tuning | fuzzy string matching in Python | 1 | `pkg:pypi/rapidfuzz`, `pkg:pypi/wcwidth`, `pkg:pypi/levenshtein` | 3/6 |
| holdout | render Markdown to HTML in Python | 1 | `pkg:pypi/markdown`, `pkg:pypi/markdownify`, `pkg:pypi/html-to-markdown` | 6/6 |
| holdout | WebSocket server in Rust | 1 | `pkg:cargo/tungstenite`, `pkg:cargo/tokio-websockets`, `pkg:cargo/jsonrpsee-server` | 5/7 |
| holdout | ORM for PostgreSQL in Go | 1 | `pkg:golang/github.com/uptrace/bun`, `pkg:golang/github.com/huandu/go-sqlbuilder`, `pkg:golang/github.com/mattn/go-sqlite3` | 1/7 |
| holdout | parse CSV files in Node.js | 1 | `pkg:npm/csv`, `pkg:npm/%40humanfs/node`, `pkg:npm/%40jsonjoy.com/fs-node` | 6/7 |
| holdout | upload files to S3 from PHP | 1 | `pkg:composer/league/flysystem-aws-s3-v3`, `pkg:composer/league/flysystem-async-aws-s3`, `pkg:composer/vich/uploader-bundle` | 3/3 |
| holdout | in-memory cache with TTL in Python | 1 | `pkg:pypi/cachebox`, `pkg:pypi/cachelib`, `pkg:pypi/cachetools` | 3/7 |
| holdout | progress bar for terminal apps in Rust | 1 | `pkg:cargo/indicatif`, `pkg:cargo/console`, `pkg:cargo/wl-clipboard-rs` | 1/5 |
| holdout | Kafka client for Python | 1 | `pkg:pypi/confluent-kafka`, `pkg:pypi/kafka-python`, `pkg:pypi/aiokafka` | 4/5 |
| holdout | PostgreSQL database container image | miss |  | 0/6 |
| holdout | mock HTTP requests in Ruby tests | 2 | `pkg:gem/http`, `pkg:gem/webmock`, `pkg:gem/rspec-mocks` | 2/3 |
