#!/usr/bin/env python3
"""
Reempaqueta un directorio con XML editado como archivo .docx.

Si se provee el .docx original, respeta el orden de archivos interno,
lo cual es importante para que Word lo abra correctamente.

Uso:
    python pack.py <directorio> <salida.docx> [--original <modelo.docx>]

Ejemplo:
    python pack.py modelos/pollina_unpacked/ outputs/NUEVA.docx --original modelos/POLLINA.docx
"""
import zipfile
import sys
import os
import argparse


def pack(input_dir: str, output_docx: str, original_docx: str = None) -> None:
    """Reempaquetar un directorio como .docx."""
    if not os.path.isdir(input_dir):
        sys.exit(f"Error: directorio no encontrado: {input_dir}")

    os.makedirs(os.path.dirname(os.path.abspath(output_docx)), exist_ok=True)

    with zipfile.ZipFile(output_docx, 'w', zipfile.ZIP_DEFLATED) as zout:
        if original_docx and os.path.exists(original_docx):
            # Usar el orden de archivos del original para compatibilidad con Word
            with zipfile.ZipFile(original_docx, 'r') as zorig:
                orig_names = zorig.namelist()

            for name in orig_names:
                # Normalizar separadores según el SO
                file_path = os.path.join(input_dir, os.path.normpath(name))
                if os.path.isfile(file_path):
                    zout.write(file_path, name)
                    continue
                # Fallback con separadores directos
                file_path2 = os.path.join(input_dir, name)
                if os.path.isfile(file_path2):
                    zout.write(file_path2, name)
        else:
            # Sin original: empaquetar todo el directorio
            for root, dirs, files in os.walk(input_dir):
                dirs.sort()
                files.sort()
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, input_dir).replace(os.sep, '/')
                    zout.write(file_path, arcname)

    print(f"✓ Empaquetado: {output_docx}")


def main():
    parser = argparse.ArgumentParser(description='Reempaquetar directorio como .docx')
    parser.add_argument('input_dir', help='Directorio con el XML desempaquetado')
    parser.add_argument('output_docx', help='Archivo .docx de salida')
    parser.add_argument('--original', help='.docx original (para preservar orden de archivos)')
    args = parser.parse_args()
    pack(args.input_dir, args.output_docx, args.original)


if __name__ == "__main__":
    main()
