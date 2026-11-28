"""CLI-belépési pont: szakaszonkénti alparancsok (convert, később chunk, index, …)."""

import argparse
import sys

from rag_api.config import Settings
from rag_api.engine.detect import EngineError
from rag_api.engine.download import install_engine
from rag_api.models import ModelError, download_model
from rag_api.ingestion.convert import convert_html


def main() -> None:
    # Windows pipe/konzol cp1252 kódolása mellett a magyar ő, ű jelek
    # UnicodeEncodeError-t okoznának; a nem kódolható karaktert ?-re cseréljük.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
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
    model_parser = subparsers.add_parser("model", help="Modellfájlok (GGUF) kezelése")
    model_subparsers = model_parser.add_subparsers(dest="model_command", required=True)
    model_download_parser = model_subparsers.add_parser(
        "download",
        help="A pinált embedding modell letöltése (az LLM letöltés még nem implementált)",
    )
    model_download_parser.add_argument(
        "target",
        nargs="?",
        choices=("embedding", "llm"),
        default=None,
        help=(
            "Mit töltsön le: embedding vagy llm; hiányában a use_local_llm "
            "dönt (alap: embedding)"
        ),
    )
    model_download_parser.add_argument(
        "--force", action="store_true", help="Újraletöltés, ha a modell már megvan"
    )
    serve_parser = subparsers.add_parser("serve", help="Az API indítása induláskori végpont-ellenőrzéssel")
    subparsers.add_parser(
        "index", help="A markdown-korpusz vektorindexének teljes újraépítése"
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
    if args.command == "model" and args.model_command == "download":
        sys.exit(run_model_download(Settings(), target=args.target, force=args.force))
    if args.command == "serve":
        sys.exit(run_serve(Settings()))
    if args.command == "index":
        sys.exit(run_index(Settings()))


def run_model_download(settings: Settings, *, target: str | None = None, force: bool = False) -> int:
    """A pinált modell letöltése; a target defaultját a use_local_llm dönti.

    Az `llm` target — az LLM letöltés implementálásáig — letöltés nélkül,
    érthető hibával zár (a README továbbfejlesztési lehetőségként dokumentálja).
    """
    if target is None:
        if settings.use_local_llm:
            print(
                "HIBA: a default target az LLM modellt is igényelné "
                "(use_local_llm=true), de az LLM letöltése még nem implementált. "
                "Explicit letöltés: rag-api model download embedding",
                file=sys.stderr,
            )
            return 1
        target = "embedding"
    if target == "llm":
        print(
            "HIBA: az LLM modell letöltése még nem implementált "
            "(továbbfejlesztési lehetőség). Jelenleg csak az embedding modell "
            "tölthető: rag-api model download embedding",
            file=sys.stderr,
        )
        return 1
    try:
        result = download_model(settings, force=force)
    except ModelError as error:
        print(f"HIBA: {error}", file=sys.stderr)
        return 1
    if result.reused:
        print(f"A modell már letöltve ({result.file}): {result.target}")
        return 0
    print(f"Kész: {result.file} letöltve ide: {result.target}")
    print(f"  forrás: {result.repo}@{result.revision[:12]}")
    print(f"  méret: {result.size_bytes / (1024 * 1024):.1f} MB (sha256 ellenőrizve)")
    return 0


def run_serve(settings: Settings) -> int:
    """Preflight, majd az API indítása a Settings cím-portjén (D8).

    Preflight-hiba esetén az app importálása és indítása sem történik meg.
    """
    from rag_api.serve import ServePreflightError, run_preflight

    try:
        report = run_preflight(settings)
    except ServePreflightError as error:
        print(f"HIBA: {error}", file=sys.stderr)
        return 1
    for warning in report.warnings:
        print(f"FIGYELMEZTETÉS: {warning}", file=sys.stderr)
    print(f"Preflight ok: {', '.join(report.checked)}")
    # Induláskori index-guard (D8): elavult vagy hiányzó index = telepítési hiba,
    # nem kéréskori hiba — az alkalmazás nem indul el, a megoldás nevesítve.
    from rag_api.store.guard import IndexNotReady, ensure_index_ready

    try:
        ensure_index_ready(settings)
    except IndexNotReady as error:
        print(f"HIBA: {error}", file=sys.stderr)
        return 1
    import uvicorn

    uvicorn.run(
        "rag_api.api.app:app", host=settings.api_host, port=settings.api_port,
        limit_concurrency=20,  # ~20 egyidejű kérés fér rá az egy workerre, fölötte 503
    )
    return 0


def run_index(settings: Settings, embeddings=None) -> int:
    """Teljes vektorindex-újrakepítés a markdown-korpuszból; a kilépési kód a hibát jelzi."""
    from rag_api.store.chunking import ChunkingError
    from rag_api.store.embeddings import build_embeddings
    from rag_api.store.indexing import IndexBuildError, build_index

    try:
        result = build_index(settings, embeddings or build_embeddings(settings))
    except (ChunkingError, IndexBuildError) as error:
        print(f"HIBA: {error}", file=sys.stderr)
        return 1
    print(f"Index kész: {result.chunk_count} chunk, dim={result.dim}")
    print(f"  modell: {result.identity}")
    print(
        f"  tároló: {result.persist_directory} "
        f"(collection: {result.collection_name})"
    )
    return 0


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
