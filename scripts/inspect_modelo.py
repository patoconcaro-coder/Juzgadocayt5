#!/usr/bin/env python3
"""
Inspeccionar el contenido de un modelo .docx.

Muestra los párrafos del documento con su texto plano y número de índice.
Útil para identificar exactamente qué texto buscar antes de crear el JSON
de reemplazos.

Uso:
    python inspect_modelo.py modelos/POLLINA.docx
    python inspect_modelo.py modelos/POLLINA.docx --buscar "POLLINA"
    python inspect_modelo.py modelos/POLLINA.docx --parrafo 42
    python inspect_modelo.py modelos/POLLINA.docx --parrafo 42 --xml
    python inspect_modelo.py modelos/POLLINA.docx --buscar "349846" --xml
"""
import sys
import os
import zipfile
import argparse

sys.path.insert(0, os.path.dirname(__file__))
from xml_utils import get_all_paragraphs, get_paragraph_text


def inspect_modelo(docx_path: str, buscar: str = None,
                   num_parrafo: int = None, mostrar_xml: bool = False) -> None:
    if not os.path.exists(docx_path):
        sys.exit(f"Archivo no encontrado: {docx_path}")

    with zipfile.ZipFile(docx_path, 'r') as z:
        with z.open('word/document.xml') as f:
            doc_xml = f.read().decode('utf-8')

    paragraphs = get_all_paragraphs(doc_xml)

    # Modo: mostrar párrafo específico por número
    if num_parrafo is not None:
        if 0 <= num_parrafo < len(paragraphs):
            p = paragraphs[num_parrafo]
            text = get_paragraph_text(p)
            print(f"Párrafo [{num_parrafo}]: '{text}'")
            if mostrar_xml:
                print(f"\nXML:")
                print(p)
        else:
            print(f"Párrafo {num_parrafo} no existe. El documento tiene {len(paragraphs)} párrafos (0-{len(paragraphs)-1}).")
        return

    # Modo: listar todos (o filtrar por búsqueda)
    found = 0
    total_non_empty = 0

    for i, p in enumerate(paragraphs):
        text = get_paragraph_text(p)
        if not text.strip():
            continue
        total_non_empty += 1

        if buscar and buscar.lower() not in text.lower():
            continue

        # Truncar texto largo para la vista
        display = text[:110] + '...' if len(text) > 110 else text
        print(f"[{i:3d}] {display}")

        if mostrar_xml:
            # Mostrar XML resumido
            xml_preview = p[:300] + '...' if len(p) > 300 else p
            print(f"       XML: {xml_preview}")
            print()

        found += 1

    print()
    if buscar:
        print(f"Encontrados: {found} párrafo(s) que contienen '{buscar}'")
    else:
        print(f"Total: {len(paragraphs)} párrafos ({total_non_empty} con texto)")


def main():
    parser = argparse.ArgumentParser(
        description='Inspeccionar el contenido de un modelo .docx'
    )
    parser.add_argument('docx', help='Archivo .docx a inspeccionar')
    parser.add_argument('--buscar', '-b', help='Filtrar párrafos que contengan este texto')
    parser.add_argument('--parrafo', '-p', type=int,
                        help='Mostrar solo el párrafo con este número de índice')
    parser.add_argument('--xml', '-x', action='store_true',
                        help='Mostrar también el XML de cada párrafo encontrado')
    args = parser.parse_args()

    inspect_modelo(args.docx, args.buscar, args.parrafo, args.xml)


if __name__ == '__main__':
    main()
