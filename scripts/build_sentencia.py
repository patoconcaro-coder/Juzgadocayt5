#!/usr/bin/env python3
"""
Generador de sentencias — Fuero CAyT CABA

Toma un archivo JSON con los reemplazos del caso nuevo, aplica cada
reemplazo sobre el modelo .docx correspondiente y genera el archivo
de salida en /outputs/.

Uso:
    python build_sentencia.py <caso.json>
    python build_sentencia.py casos/algarra/caso.json

Estructura del JSON:
    {
      "modelo":  "POLLINA",          ← nombre del .docx en /modelos/ (sin extensión)
      "caso":    "algarra",          ← nombre para el archivo de salida
      "reemplazos": [
        { "buscar": "TEXTO EN MODELO", "reemplazar_con": "TEXTO NUEVO" },
        ...
      ]
    }

Ver casos/esquema_caso.json para un ejemplo completo con anotaciones.
"""
import json
import os
import sys
import tempfile
import argparse
from pathlib import Path

# Agregar scripts/ al path para importar módulos hermanos
sys.path.insert(0, os.path.dirname(__file__))

from office.unpack import unpack
from office.pack import pack
from xml_utils import replace_in_document, get_paragraph_text, get_all_paragraphs

MARKER = '🟨[FALTA INFORMACIÓN EN EXPEDIENTE]🟨'
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_caso(json_path: str) -> dict:
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def process_caso(json_path: str) -> str:
    """
    Procesar un caso y generar la sentencia .docx.

    Returns:
        Path al archivo generado.
    """
    caso = load_caso(json_path)

    modelo_nombre = caso.get('modelo', 'POLLINA')
    modelo_path = PROJECT_ROOT / 'modelos' / f'{modelo_nombre}.docx'

    if not modelo_path.exists():
        print(f"ERROR: Modelo no encontrado: {modelo_path}")
        print("  → Copiá el archivo .docx firmado en la carpeta /modelos/")
        sys.exit(1)

    caso_nombre = caso.get('caso', Path(json_path).stem)
    output_dir = PROJECT_ROOT / 'outputs'
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f'SENTENCIA_{caso_nombre.upper()}.docx'

    reemplazos = caso.get('reemplazos', [])

    print(f"\n{'='*60}")
    print(f"  Caso:   {caso_nombre}")
    print(f"  Modelo: {modelo_nombre}.docx")
    print(f"  Reemplazos: {len(reemplazos)}")
    print(f"{'='*60}\n")

    with tempfile.TemporaryDirectory() as tmpdir:
        unpacked = os.path.join(tmpdir, 'unpacked')

        # 1. Desempaquetar el modelo
        unpack(str(modelo_path), unpacked)

        # 2. Leer document.xml
        doc_xml_path = os.path.join(unpacked, 'word', 'document.xml')
        with open(doc_xml_path, 'r', encoding='utf-8') as f:
            doc_xml = f.read()

        # 3. Aplicar reemplazos
        not_found = []
        for r in reemplazos:
            # Ignorar entradas que son solo comentarios (_nota, etc.)
            old = r.get('buscar', '').strip()
            new = r.get('reemplazar_con', MARKER)
            if not old or old.startswith('_'):
                continue

            doc_xml_after = replace_in_document(doc_xml, old, new)
            if doc_xml_after == doc_xml:
                not_found.append(old)
                print(f"  ✗ No encontrado: '{old[:70]}'")
            else:
                label_old = old[:45] + '...' if len(old) > 45 else old
                label_new = new[:45] + '...' if len(new) > 45 else new
                print(f"  ✓ '{label_old}' → '{label_new}'")
            doc_xml = doc_xml_after

        # 4. Guardar document.xml modificado
        with open(doc_xml_path, 'w', encoding='utf-8') as f:
            f.write(doc_xml)

        # 5. Reempaquetar como .docx
        pack(unpacked, str(output_path), str(modelo_path))

    # 6. Resumen de situación
    print(f"\n{'='*60}")
    print(f"  ✓ Sentencia generada: {output_path}")

    marker_count = doc_xml.count(MARKER)
    if marker_count:
        print(f"\n  ⚠️  {marker_count} dato(s) faltante(s) marcados con 🟨")
        print("     Revisá y completá manualmente el documento.")

    if not_found:
        print(f"\n  ⚠️  {len(not_found)} texto(s) no encontrado(s) en el modelo:")
        for t in not_found:
            label = t[:70] + '...' if len(t) > 70 else t
            print(f"     - '{label}'")
        print("     Usá inspect_modelo.py para verificar el texto exacto en el .docx")

    print(f"{'='*60}\n")

    return str(output_path)


def main():
    parser = argparse.ArgumentParser(
        description='Generador de sentencias CAyT — aplica reemplazos de un JSON sobre el modelo .docx'
    )
    parser.add_argument(
        'caso_json',
        help='Archivo JSON con los datos y reemplazos del caso (ej: casos/algarra/caso.json)'
    )
    args = parser.parse_args()

    if not os.path.exists(args.caso_json):
        parser.error(f"Archivo no encontrado: {args.caso_json}")

    process_caso(args.caso_json)


if __name__ == '__main__':
    main()
