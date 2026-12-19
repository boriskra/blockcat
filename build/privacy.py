"""Scrub personal data from registry metadata before it is published.

What it does (see README "Personal data"):
- removes user names embedded in URLs (https://someone@github.com/... -> https://github.com/...)
- replaces e-mail addresses in free text with "[email removed]"; protocol identifiers such as
  git@github.com or aes256-gcm@openssh.com are left alone
- shortens descriptions to their first paragraph (at most 300 characters), which drops the long
  READMEs some registries return, with their quotes, credits and contact lines
- keeps the raw license field only when it is a short license name, not a pasted license text
  (pasted texts carry copyright lines with people's names)
- drops keywords that are just the repository owner's account name (often a person's handle)
- applies an optional redaction list (block id -> phrases) built from a manual review; the list
  itself names people, so it stays out of the published repo
"""
import json, re

EMAIL = re.compile(r"(?<![\w.%+-])([A-Za-z0-9._%+-]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
TECH_EMAIL_DOMAINS = ("openssh.com",)
CODE_HOSTS = ("github.com", "gitlab.com", "bitbucket.org", "codeberg.org")
USERINFO = re.compile(r"^((?:git\+)?[a-z][a-z0-9+.-]*://)[^/@\s]+@", re.I)
COPYRIGHT = re.compile(r"copyright|\(c\)|©|all rights reserved|permission is hereby", re.I)
REDACTED = "[person]"


def _email_sub(m):
    local, domain = m.group(1), m.group(2).lower()
    if domain.endswith(TECH_EMAIL_DOMAINS) or (local == "git" and domain in CODE_HOSTS):
        return m.group(0)
    return "[email removed]"


def scrub_text(s):
    if not s:
        return s
    s = re.sub(r"mailto:\S+", "[email removed]", s)
    s = EMAIL.sub(_email_sub, s)
    return re.sub(r"(https?://)[^/@\s]+@", r"\1", s)


def scrub_url(u):
    if not u:
        return None
    u = u.strip()
    if u.lower().startswith("mailto:") or (EMAIL.fullmatch(u) and not u.startswith("git@")):
        return None
    return USERINFO.sub(r"\1", u)


def short_summary(desc, limit=300):
    if not desc:
        return ""
    para = re.split(r"\n\s*\n", desc.strip(), maxsplit=1)[0]
    s = re.sub(r"\s+", " ", para).strip()
    # a summary this function already cut ("..." added, so up to limit + 3 long) is left as it is
    if len(s) > limit and not (s.endswith("...") and len(s) <= limit + 3):
        cut = s[:limit]
        end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        s = cut[:end + 1] if end > limit // 2 else cut[:cut.rfind(" ")].rstrip(",;:") + "..."
    return scrub_text(s)


def license_raw(s):
    if not s:
        return None
    s = s.strip()
    if len(s) > 60 or "\n" in s or COPYRIGHT.search(s) or "@" in s:
        return None
    return s


def load_redactions(path):
    if not path:
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def redact(text, phrases):
    for p in phrases or []:
        text = text.replace(p, REDACTED)
    return text


def scrub_keywords(raw, name, project, phrases=None):
    """Comma-separated registry keywords -> cleaned list."""
    parts = (project or "").split("/")
    owner = parts[1].lower() if len(parts) >= 2 and parts[0] in CODE_HOSTS else None
    out = []
    for k in (raw or "").split(","):
        k = redact(scrub_text(k.strip()), phrases)
        if not k or "[email removed]" in k:
            continue
        if owner and k.lower() == owner and owner not in name.lower():
            continue
        out.append(k)
    return out
