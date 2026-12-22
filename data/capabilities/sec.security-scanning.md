# Security scanning (`sec.security-scanning`)

Vulnerability scanning, sanitizing, SAST, secrets detection.

78 listed blocks. Top 25 per language by evidence rank (Beta lower bound, public evidence only).

## javascript (44)

| block | rank | summary |
|---|---|---|
| `pkg:npm/helmet` | 0.95 | help secure Express/Connect apps with various HTTP headers |
| `pkg:npm/sanitize-html` | 0.94 | Clean up user-submitted HTML, preserving allowlisted elements and allowlisted attributes on a per-element basi |
| `pkg:npm/xss` | 0.90 | Sanitize untrusted HTML (to prevent XSS) with a configuration specified by a Whitelist |
| `pkg:npm/react-helmet-async` | 0.89 | Thread-safe Helmet for React 16–18, with native support for React 19+ |
| `pkg:npm/sanitize-filename` | 0.88 | Sanitize a string for use as a filename |
| `pkg:npm/dompurify` | 0.88 | DOMPurify is a DOM-only, super-fast, uber-tolerant XSS sanitizer for HTML, MathML and SVG. It runs as JavaScri |
| `pkg:npm/filenamify` | 0.83 | Convert a string to a valid safe filename |
| `pkg:npm/%40fastify/helmet` | 0.83 | Important security headers for Fastify |
| `pkg:npm/isomorphic-dompurify` | 0.82 | Makes it possible to use DOMPurify on server and client in the same way. |
| `pkg:npm/is-unsafe` | 0.80 | Zero-dependency, DOM-free, pure predicate for detecting unsafe strings across HTML, XML, SVG, SQL, SHELL, and  |
| `pkg:npm/%40elysiajs/cors` | 0.79 | Elysia plugin to support Cross Origin Requests (CORs) |
| `pkg:npm/parse-domain` | 0.78 | Splits a hostname into subdomains, domain and (effective) top-level domains |
| `pkg:npm/snyk` | 0.77 | snyk library and cli utility |
| `pkg:npm/recheck` | 0.76 | The trustworthy ReDoS checker |
| `pkg:npm/ultrahtml` | 0.75 | A 1.75kB library for enhancing `html`. `ultrahtml` has zero dependencies and is compatible with any JavaScript |
| `pkg:npm/remix-utils` | 0.75 | This package contains simple utility functions to use with [React Router](https://reactrouter.com/). |
| `pkg:npm/helmet-csp` | 0.73 | Content Security Policy middleware |
| `pkg:npm/csrf-csrf` | 0.71 | A utility package to help implement stateless CSRF protection using the signed Double Submit Cookie Pattern in |
| `pkg:npm/%40adonisjs/cors` | 0.68 | CORS middleware for AdonisJS HTTP server |
| `pkg:npm/validator` | 0.67 | String validation and sanitization |
| `pkg:npm/cors` | 0.62 | Node.js CORS middleware |
| `pkg:npm/nextjs-cors` | 0.61 | Nextjs-Cors is a node.js package to provide a middleware that can be used to enable CORS with various options  |
| `pkg:npm/ae-cvss-calculator` | 0.61 | A CVSS vector modeling and score calculation implementation for all CVSS versions by {metæffekt}. |
| `pkg:npm/exceljs-hardened` | 0.61 | Unofficial security-hardened fork of exceljs, patching known unpatched vulnerabilities in the upstream (unmain |
| `pkg:npm/%40jongleberry/vurst-html` | 0.60 | Rust + N-API: HTML sanitization, extraction, and boilerstrip. |

## php (13)

| block | rank | summary |
|---|---|---|
| `pkg:composer/symfony/security-csrf` | 0.89 | Symfony Security Component - CSRF Library |
| `pkg:composer/symfony/html-sanitizer` | 0.88 | Provides an object-oriented API to sanitize untrusted HTML input for safe insertion into a document's DOM. |
| `pkg:composer/enshrined/svg-sanitize` | 0.72 | An SVG sanitizer for PHP |
| `pkg:composer/nette/http` | 0.67 | 🌐 Nette HTTP: the request, response, URL, cookies, sessions and file uploads as objects, with sanitized input  |
| `pkg:composer/latte/latte` | 0.67 | ☕ Latte: the safest template engine for PHP. Context-sensitive escaping stops XSS, tags speak PHP, and n:attri |
| `pkg:composer/nette/forms` | 0.64 | 📝 Nette Forms: secure forms with one set of validation rules for server and browser, CSRF protection, and rend |
| `pkg:composer/typo3/html-sanitizer` | 0.60 | HTML sanitizer aiming to provide XSS-safe markup based on explicitly allowed tags, attributes and values. |
| `pkg:composer/rhukster/dom-sanitizer` | 0.58 | A simple but effective DOM/SVG/MathML Sanitizer for PHP 7.4+ |
| `pkg:composer/automattic/tracks-shared-utils` | 0.57 | Shared allowlist and sanitization for URLs sent to Tracks. |
| `pkg:composer/wikimedia/css-sanitizer` | 0.56 | Classes to parse and sanitize CSS |
| `pkg:composer/asm89/stack-cors` | 0.50 | Cross-origin resource sharing library and stack middleware |
| `pkg:composer/nelmio/cors-bundle` | 0.50 | Adds CORS (Cross-Origin Resource Sharing) headers support in your Symfony application |
| `pkg:composer/stevebauman/purify` | 0.45 | An HTML Purifier / Sanitizer for Laravel |

## python (13)

| block | rank | summary |
|---|---|---|
| `pkg:pypi/nh3` | 0.84 | Python binding to Ammonia HTML sanitizer Rust crate |
| `pkg:pypi/flask-cors` | 0.76 | A Flask extension simplifying CORS support |
| `pkg:pypi/pip-audit` | 0.75 | A tool for scanning Python environments for known vulnerabilities |
| `pkg:pypi/csp-toolkit` | 0.72 | Parse, analyze, generate, and find bypasses in Content Security Policy headers |
| `pkg:pypi/agent-sanitizer` | 0.68 | Python client for agent-sanitizer: a thin bridge to the Node.js CLI for byte-identical sanitization verdicts. |
| `pkg:pypi/safety` | 0.67 | Scan dependencies for known vulnerabilities and licenses. |
| `pkg:pypi/sanitize-filename` | 0.60 | A permissive filename sanitizer. |
| `pkg:pypi/libsast` | 0.60 | A generic SAST library built on top of tree-sitter, semgrep, and regex |
| `pkg:pypi/navi-sanitize` | 0.57 | Deterministic sanitization for untrusted text: strips invisible and control characters, applies NFKC and repla |
| `pkg:pypi/nvdlib` | 0.55 | A simple wrapper for the National Vulnerability CVE/CPE API |
| `pkg:pypi/njsscan` | 0.46 | njsscan is a SAST tool that can find insecure code patterns in your Node.js applications. |
| `pkg:pypi/cycode` | 0.46 | Boost security in your dev lifecycle via SAST, SCA, Secrets & IaC scanning. |
| `pkg:pypi/onyx-devtools-audit` | 0.41 | Vulnerability auditor for onyx-devtools |

## ruby (6)

| block | rank | summary |
|---|---|---|
| `pkg:gem/rails-html-sanitizer` | 0.96 | HTML sanitization for Rails applications |
| `pkg:gem/brakeman` | 0.82 | Brakeman detects security vulnerabilities in Ruby on Rails applications via static analysis. |
| `pkg:gem/sanitize` | 0.79 | Sanitize is an allowlist-based HTML and CSS sanitizer. It removes all HTML and/or CSS from a string except the |
| `pkg:gem/auth-sanitizer` | 0.58 | 🧼 Configurable KV output redaction. Sanitize/filter your secrets. |
| `pkg:gem/cvss-suite` | 0.57 | This Ruby gem calculates the score based on the vector of the Common Vulnerability Scoring System (https://www |
| `pkg:gem/angular_rails_csrf` | 0.46 | AngularJS style CSRF protection for Rails |

## rust (2)

| block | rank | summary |
|---|---|---|
| `pkg:cargo/actix-cors` | 0.45 | Cross-Origin Resource Sharing (CORS) controls for Actix Web |
| `pkg:cargo/cvss` | 0.41 | Common Vulnerability Scoring System parser/serializer |
