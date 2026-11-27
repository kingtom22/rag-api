"""CLI-belépési pont: szakaszonkénti alparancsok (convert, később chunk, index, …)."""

import argparse
import sys

from rag_api.config import Settings
from rag_api.engine.detect import EngineError
from rag_api.engine.download import install_engine
from rag_api.ingestion.convert import convert_html


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="rag-api",
        description="RAG backend — magyar munkajogi korpusz előkészítése és kiszolgálása",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("convert", help="HTML-források konvertálása markdownba")
    engine_parser = subparsers.add_parser("engine", help="Lokális modellmotor (llama.cpp) kezelése")
    engine_subparsers = engine_parser.add_subparsers(dest="engine_command", required=True)
    download_parser = engine_subparsers.add_parser(
        "download", help="A megfelelő llama.cpp build felismerése és letöltése"
    )
    download_parser.add_argument(
        "--backend",
        choices=("auto", "cpu", "vulkan", "cuda"),
        default="auto",
        help="Build-választás felülírása (alap: automatikus felismerés)",
    )
    download_parser.add_argument(
        "--force", action="store_true", help="Újraletöltés, ha a motor már letöltve van"
    )
    args = parser.parse_args()
    if args.command == "convert":
        sys.exit(run_convert(Settings()))
    if args.command == "engine" and args.engine_command == "download":
        sys.exit(
            run_engine_download(
                Settings(), backend=args.backend, force=args.force
            )
        )


def run_engine_download(settings: Settings, *, backend: str = "auto", force: bool = False) -> int:
    """A lokális modellmotor letöltése a Settings szerint; a kilépési kód jelzi a hibát."""
    try:
        result = install_engine(
            settings,
            backend_override=None if backend == "auto" else backend,
            force=force,
        )
    except EngineError as error:
        print(f"HIBA: {error}", file=sys.stderr)
        return 1
    if result.reused:
        print(f"A motor már letöltve ({result.tag}): {result.install_dir}")
        print(f"llama-server: {result.llama_server}")
        return 0
    print(f"Kész: {result.tag} telepítve ide: {result.install_dir}")
    for name in result.assets:
        print(f"  asset: {name}")
    print(f"  összesen: {result.total_bytes / (1024 * 1024):.1f} MB")
    print(f"llama-server: {result.llama_server}")
    return 0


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
