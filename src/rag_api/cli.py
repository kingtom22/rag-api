"""CLI-belépési pont: szakaszonkénti alparancsok (convert, később chunk, index, …)."""

import argparse
import sys

from rag_api.config import Settings
from rag_api.ingestion.convert import convert_html


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="rag-api",
        description="RAG backend — magyar munkajogi korpusz előkészítése és kiszolgálása",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("convert", help="HTML-források konvertálása markdownba")
    args = parser.parse_args()
    if args.command == "convert":
        sys.exit(run_convert(Settings()))


def run_convert(settings: Settings) -> int:
    """Az összes forrás HTML-t markdownná alakítja; a kilépési kód jelzi a hibát.

    Egy hibás fájl nem állítja le a futást: a hiba stderrre kerül a fájl
    nevével, a többi fájl feldolgozása folytatódik.
    """
    source = settings.source_dir / "html"
    if not source.is_dir():
        print(f"HIBA: a forráskönyvtár nem létezik: {source}", file=sys.stderr)
        return 1
    html_files = sorted(source.glob("*.html"))
    if not html_files:
        print(f"HIBA: nincsenek HTML-fájlok a forráskönyvtárban: {source}", file=sys.stderr)
        return 1
    settings.markdown_dir.mkdir(parents=True, exist_ok=True)
    failures = 0
    for path in html_files:
        target = settings.markdown_dir / (path.stem + ".md")
        try:
            markdown = convert_html(path.read_text(encoding="utf-8"))
        except Exception as error:  # szándékosan tág: bármely fájlhiba nevezve legyen
            failures += 1
            print(f"HIBA: {path.name}: {error}", file=sys.stderr)
            continue
        target.write_text(markdown, encoding="utf-8")
        print(f"{path.name} -> {target} ({len(markdown)} karakter)")
    print(
        f"Kész: {len(html_files) - failures}/{len(html_files)} fájl "
        f"konvertálva ide: {settings.markdown_dir}"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    main()
