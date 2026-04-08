#!/usr/bin/env python3
"""
Extraer y mostrar el texto de PDFs del expediente judicial.

Uso:
    python leer_pdf.py DEMANDA.pdf
    python leer_pdf.py EXPEDIENTE.pdf --paginas 1-10
    python leer_pdf.py EXPEDIENTE.pdf --buscar "DGLH"
    python leer_pdf.py EXPEDIENTE.pdf --buscar "actuación" --paginas 1-50

Requiere: pip install pdfplumber
"""
import sys
import os
import argparse


def parse_page_range(paginas: str, total: int) -> range:
    """Parsear '1-10' o '5' a un range de índices (base 0)."""
    parts = paginas.split('-')
    if len(parts) == 2:
        start = max(0, int(parts[0]) - 1)
        end = min(total, int(parts[1]))
        return range(start, end)
    else:
        n = int(parts[0]) - 1
        return range(max(0, n), min(total, n + 1))


def leer_pdf(pdf_path: str, paginas: str = None, buscar: str = None) -> None:
    try:
        import pdfplumber
    except ImportError:
        sys.exit(
            "pdfplumber no está instalado.\n"
            "Ejecutá:  pip install pdfplumber\n"
            "O:        pip install -r requirements.txt"
        )

    if not os.path.exists(pdf_path):
        sys.exit(f"Archivo no encontrado: {pdf_path}")

    with pdfplumber.open(pdf_path) as pdf:
        total = len(pdf.pages)
        page_range = parse_page_range(paginas, total) if paginas else range(total)

        print(f"PDF: {pdf_path}  ({total} páginas totales)")
        if paginas:
            print(f"Mostrando páginas: {paginas}")
        if buscar:
            print(f"Filtrando por: '{buscar}'")
        print('=' * 60)

        pages_shown = 0
        for i in page_range:
            if i >= total:
                break
            page = pdf.pages[i]
            text = page.extract_text() or ''

            if buscar and buscar.lower() not in text.lower():
                continue

            print(f"\n{'─'*20} Página {i + 1} {'─'*20}")
            print(text)
            pages_shown += 1

        print(f"\n{'='*60}")
        print(f"Páginas mostradas: {pages_shown}")


def main():
    parser = argparse.ArgumentParser(
        description='Extraer texto de un PDF del expediente judicial'
    )
    parser.add_argument('pdf', help='Archivo PDF (demanda, contestación o expediente)')
    parser.add_argument('--paginas', '-p',
                        help='Rango de páginas a leer, ej: 1-20 o 5')
    parser.add_argument('--buscar', '-b',
                        help='Mostrar solo páginas que contengan este texto')
    args = parser.parse_args()

    leer_pdf(args.pdf, args.paginas, args.buscar)


if __name__ == '__main__':
    main()
