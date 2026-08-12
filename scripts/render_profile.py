import argparse
import html
import json
from pathlib import Path
from urllib.parse import urlsplit


def _page(snapshot: dict, locale: str, base_url: str) -> str:
    profile = snapshot["profile"]
    other_locale = "ru" if locale == "en" else "en"
    path = "" if locale == "en" else "/ru/"
    other_path = "/ru/" if other_locale == "ru" else "/"
    canonical = f"{base_url.rstrip('/')}{path or '/'}"
    person = {
        "@type": "Person",
        "name": profile["name"][locale],
        "description": profile["summary"][locale],
        "email": profile["email"],
        "knowsAbout": [skill[locale] for skill in profile["skills"]],
        "sameAs": [link["url"] for link in profile["links"]],
    }
    structured_data = {
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "mainEntity": person,
    }
    structured_data_json = (
        json.dumps(structured_data, ensure_ascii=False, indent=2)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    skills = "".join(
        f"<li>{html.escape(skill[locale])}</li>" for skill in profile["skills"]
    )
    links = "".join(
        f'<li><a href="{html.escape(link["url"], quote=True)}">'
        f'{html.escape(link["label"])}</a></li>'
        for link in profile["links"]
    )
    return f"""<!doctype html>
<html lang="{locale}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(profile["name"][locale])} — {html.escape(profile["headline"][locale])}</title>
  <meta name="description" content="{html.escape(profile["summary"][locale], quote=True)}">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en" href="{base_url.rstrip('/')}/">
  <link rel="alternate" hreflang="ru" href="{base_url.rstrip('/')}/ru/">
  <link rel="alternate" hreflang="x-default" href="{base_url.rstrip('/')}/">
  <script type="application/ld+json">{structured_data_json}</script>
</head>
<body>
  <main>
    <h1>{html.escape(profile["name"][locale])}</h1>
    <p>{html.escape(profile["headline"][locale])}</p>
    <p>{html.escape(profile["summary"][locale])}</p>
    <h2>{"Skills" if locale == "en" else "Навыки"}</h2>
    <ul>{skills}</ul>
    <h2>{"Links" if locale == "en" else "Ссылки"}</h2>
    <ul>{links}</ul>
    <p><a href="mailto:{html.escape(profile["email"], quote=True)}">{html.escape(profile["email"])}</a></p>
    <p><a href="{other_path}">{"Русская версия" if locale == "en" else "English version"}</a></p>
  </main>
</body>
</html>
"""


def render_site(snapshot: dict, output_dir: Path, base_url: str) -> None:
    if snapshot.get("approved") is not True:
        raise ValueError("The public profile snapshot is not approved")

    allowed_snapshot_fields = {"snapshot_version", "approved", "approved_at", "profile"}
    unexpected = set(snapshot) - allowed_snapshot_fields
    if unexpected:
        raise ValueError(f"Public profile snapshot contains an unexpected field: {sorted(unexpected)[0]}")

    allowed_profile_fields = {"name", "headline", "summary", "email", "skills", "links"}
    unexpected = set(snapshot["profile"]) - allowed_profile_fields
    if unexpected:
        raise ValueError(f"Public profile snapshot contains an unexpected field: {sorted(unexpected)[0]}")
    for link in snapshot["profile"]["links"]:
        parsed_url = urlsplit(link["url"])
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            raise ValueError("Professional links must use an absolute HTTPS URL")

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.html").write_text(
        _page(snapshot, "en", base_url), encoding="utf-8"
    )
    ru_dir = output_dir / "ru"
    ru_dir.mkdir(exist_ok=True)
    (ru_dir / "index.html").write_text(
        _page(snapshot, "ru", base_url), encoding="utf-8"
    )
    normalized_base_url = base_url.rstrip("/")
    (output_dir / "robots.txt").write_text(
        "User-agent: OAI-SearchBot\nAllow: /\n\n"
        "User-agent: GPTBot\nDisallow: /\n\n"
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {normalized_base_url}/sitemap.xml\n",
        encoding="utf-8",
    )
    (output_dir / "sitemap.xml").write_text(
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n"
        f"  <url><loc>{normalized_base_url}/</loc></url>\n"
        f"  <url><loc>{normalized_base_url}/ru/</loc></url>\n"
        "</urlset>\n",
        encoding="utf-8",
    )
    (output_dir / ".nojekyll").touch()


def main() -> None:
    parser = argparse.ArgumentParser(description="Render an approved public profile snapshot")
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dist"))
    parser.add_argument("--base-url", default="https://bagorrr.github.io")
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
    render_site(snapshot, args.output, args.base_url)


if __name__ == "__main__":
    main()
