# Security scanning (`sec.security-scanning`)

Vulnerability scanning, sanitizing, SAST, secrets detection.

73 listed blocks. Top 25 per language by evidence rank (Beta lower bound, public evidence only).

## javascript (41)

| block | rank | summary |
|---|---|---|
| `pkg:npm/helmet` | 0.95 | help secure Express/Connect apps with various HTTP headers |
| `pkg:npm/sanitize-html` | 0.93 | Clean up user-submitted HTML, preserving allowlisted elements and allowlisted attributes on a per-element basi |
| `pkg:npm/xss` | 0.90 | Sanitize untrusted HTML (to prevent XSS) with a configuration specified by a Whitelist |
| `pkg:npm/react-helmet-async` | 0.88 | Thread-safe Helmet for React 16–18, with native support for React 19+ |
| `pkg:npm/sanitize-filename` | 0.88 | Sanitize a string for use as a filename |
| `pkg:npm/dompurify` | 0.88 | DOMPurify is a DOM-only, super-fast, uber-tolerant XSS sanitizer for HTML, MathML and SVG. It runs as JavaScri |
| `pkg:npm/filenamify` | 0.85 | Convert a string to a valid safe filename |
| `pkg:npm/%40fastify/helmet` | 0.83 | Important security headers for Fastify |
| `pkg:npm/isomorphic-dompurify` | 0.82 | Makes it possible to use DOMPurify on server and client in the same way. |
| `pkg:npm/is-unsafe` | 0.80 | Zero-dependency, DOM-free, pure predicate for detecting unsafe strings across HTML, XML, SVG, SQL, SHELL, and  |
| `pkg:npm/%40elysiajs/cors` | 0.79 | Elysia plugin to support Cross Origin Requests (CORs) |
| `pkg:npm/parse-domain` | 0.78 | Splits a hostname into subdomains, domain and (effective) top-level domains |
| `pkg:npm/snyk` | 0.77 | snyk library and cli utility |
| `pkg:npm/ultrahtml` | 0.76 | A 1.75kB library for enhancing `html`. `ultrahtml` has zero dependencies and is compatible with any JavaScript |
| `pkg:npm/recheck` | 0.76 | The trustworthy ReDoS checker |
| `pkg:npm/remix-utils` | 0.74 | This package contains simple utility functions to use with [React Router](https://reactrouter.com/). |
| `pkg:npm/helmet-csp` | 0.73 | Content Security Policy middleware |
| `pkg:npm/csrf-csrf` | 0.70 | A utility package to help implement stateless CSRF protection using the signed Double Submit Cookie Pattern in |
| `pkg:npm/validator` | 0.68 | String validation and sanitization |
| `pkg:npm/%40adonisjs/cors` | 0.68 | CORS middleware for AdonisJS HTTP server |
| `pkg:npm/cors` | 0.63 | Node.js CORS middleware |
| `pkg:npm/ae-cvss-calculator` | 0.62 | A CVSS vector modeling and score calculation implementation for all CVSS versions by {metæffekt}. |
| `pkg:npm/nextjs-cors` | 0.61 | Nextjs-Cors is a node.js package to provide a middleware that can be used to enable CORS with various options  |
| `pkg:npm/lws-cors` | 0.60 | Support for setting Cross-Origin Resource Sharing (CORS) headers to lws |
| `pkg:npm/exceljs-hardened` | 0.60 | Unofficial security-hardened fork of exceljs, patching known unpatched vulnerabilities in the upstream (unmain |

## php (13)

| block | rank | summary |
|---|---|---|
| `pkg:composer/symfony/security-csrf` | 0.85 | Symfony Security Component - CSRF Library |
| `pkg:composer/symfony/html-sanitizer` | 0.84 | Provides an object-oriented API to sanitize untrusted HTML input for safe insertion into a document's DOM. |
| `pkg:composer/enshrined/svg-sanitize` | 0.68 | An SVG sanitizer for PHP |
| `pkg:composer/nette/http` | 0.60 | 🌐 Nette HTTP: the request, response, URL, cookies, sessions and file uploads as objects, with sanitized input  |
| `pkg:composer/latte/latte` | 0.60 | ☕ Latte: the safest template engine for PHP. Context-sensitive escaping stops XSS, tags speak PHP, and n:attri |
| `pkg:composer/nette/forms` | 0.56 | 📝 Nette Forms: secure forms with one set of validation rules for server and browser, CSRF protection, and rend |
| `pkg:composer/typo3/html-sanitizer` | 0.54 | HTML sanitizer aiming to provide XSS-safe markup based on explicitly allowed tags, attributes and values. |
| `pkg:composer/automattic/tracks-shared-utils` | 0.54 | Shared allowlist and sanitization for URLs sent to Tracks. |
| `pkg:composer/rhukster/dom-sanitizer` | 0.51 | A simple but effective DOM/SVG/MathML Sanitizer for PHP 7.4+ |
| `pkg:composer/nelmio/cors-bundle` | 0.48 | Adds CORS (Cross-Origin Resource Sharing) headers support in your Symfony application |
| `pkg:composer/asm89/stack-cors` | 0.47 | Cross-origin resource sharing library and stack middleware |
| `pkg:composer/wikimedia/css-sanitizer` | 0.47 | Classes to parse and sanitize CSS |
| `pkg:composer/stevebauman/purify` | 0.40 | An HTML Purifier / Sanitizer for Laravel |

## python (10)

| block | rank | summary |
|---|---|---|
| `pkg:pypi/nh3` | 0.83 | Python binding to Ammonia HTML sanitizer Rust crate |
| `pkg:pypi/flask-cors` | 0.81 | A Flask extension simplifying CORS support |
| `pkg:pypi/pip-audit` | 0.76 | A tool for scanning Python environments for known vulnerabilities |
| `pkg:pypi/csp-toolkit` | 0.68 | Parse, analyze, generate, and find bypasses in Content Security Policy headers |
| `pkg:pypi/safety` | 0.66 | Scan dependencies for known vulnerabilities and licenses. |
| `pkg:pypi/agent-sanitizer` | 0.63 | Python client for agent-sanitizer: a thin bridge to the Node.js CLI for byte-identical sanitization verdicts. |
| `pkg:pypi/sanitize-filename` | 0.54 | A permissive filename sanitizer. |
| `pkg:pypi/libsast` | 0.54 | A generic SAST library built on top of tree-sitter, semgrep, and regex |
| `pkg:pypi/navi-sanitize` | 0.51 | Deterministic sanitization for untrusted text: strips invisible and control characters, applies NFKC and repla |
| `pkg:pypi/nvdlib` | 0.48 | A simple wrapper for the National Vulnerability CVE/CPE API |

## ruby (5)

| block | rank | summary |
|---|---|---|
| `pkg:gem/loofah` | 0.94 | Loofah is a general library for manipulating and transforming HTML/XML documents and fragments, built on top o |
| `pkg:gem/rails-html-sanitizer` | 0.94 | HTML sanitization for Rails applications |
| `pkg:gem/brakeman` | 0.77 | Brakeman detects security vulnerabilities in Ruby on Rails applications via static analysis. |
| `pkg:gem/sanitize` | 0.67 | Sanitize is an allowlist-based HTML and CSS sanitizer. It removes all HTML and/or CSS from a string except the |
| `pkg:gem/omniauth-rails_csrf_protection` | 0.46 | This gem provides a mitigation against CVE-2015-9284 (Cross-Site Request Forgery on the request phrase when us |

## mcp (2)

| block | rank | summary |
|---|---|---|
| `mcp:io.github.duriantaco/skylos` | 0.50 | Dead code, security, secrets detection and code quality for Python, TypeScript, Go. |
| `mcp:io.echelongraph/echelongraph-mcp` | 0.41 | CVE, KEV, EPSS, SBOM and advisory lookups; per-CVE exposure from Shodan data (© Shodan). Keyless. |

## rust (2)

| block | rank | summary |
|---|---|---|
| `pkg:cargo/cvss` | 0.42 | Common Vulnerability Scoring System parser/serializer |
| `pkg:cargo/actix-cors` | 0.42 | Cross-Origin Resource Sharing (CORS) controls for Actix Web |
