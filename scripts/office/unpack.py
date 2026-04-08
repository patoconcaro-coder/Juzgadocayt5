#!/usr/bin/env python3
"""
Desempaqueta un archivo .docx a un directorio con su contenido XML.

Un .docx es un ZIP renombrado. Este script lo extrae para poder
editar el XML interno (word/document.xml) con Python.

Uso:
    python unpack.py <archivo.docx> <directorio_salida>

Ejemplo:
    python unpack.py modelos/POLLINA.docx modelos/pollina_unpacked/
"""
import zipfile
import sys
import os


def unpack(docx_path: str, output_dir: str) -> None:
    """Extraer el contenido de un .docx a un directorio."""
    if not os.path.exists(docx_path):
        sys.exit(f"Error: archivo no encontrado: {docx_path}")

    os.makedirs(output_dir, exist_ok=True)

    with zipfile.ZipFile(docx_path, 'r') as z:
        z.extractall(output_dir)

    print(f"✓ Desempaquetado: {docx_path} → {output_dir}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Uso: python unpack.py <archivo.docx> <directorio_salida>")
        sys.exit(1)
    unpack(sys.argv[1], sys.argv[2])
