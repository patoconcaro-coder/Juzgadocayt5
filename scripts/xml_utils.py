"""
Utilidades para manipular el XML interno de documentos Word (.docx).

Problema central: Word divide el texto en múltiples <w:r> (runs).
Ejemplo — "MARÍA ANGÉLICA POLLINA" puede estar repartida así:

    <w:r><w:t>MAR</w:t></w:r>
    <w:r><w:t>ÍA ANGÉLICA PO</w:t></w:r>
    <w:r><w:t>LLINA</w:t></w:r>

Esto hace imposible un str.replace() simple. Este módulo resuelve el
problema calculando qué runs cubren el texto buscado y reemplazando
solo esos runs, conservando intacto el resto del XML (formato, bookmarks,
proofErr, etc.).
"""
import re
import html


# ---------------------------------------------------------------------------
# Helpers de escape / unescape XML
# ---------------------------------------------------------------------------

def escape_xml(text: str) -> str:
    return html.escape(text, quote=False)


def unescape_xml(text: str) -> str:
    return html.unescape(text)


# ---------------------------------------------------------------------------
# Lectura de párrafos y runs
# ---------------------------------------------------------------------------

def get_all_paragraphs(doc_xml: str) -> list:
    """Extraer todos los <w:p> del documento."""
    return re.findall(r'<w:p[ >].*?</w:p>', doc_xml, re.DOTALL)


def get_paragraph_text(p_xml: str) -> str:
    """Texto plano de un párrafo (une todos los <w:t>)."""
    parts = re.findall(r'<w:t[^>]*>(.*?)</w:t>', p_xml, re.DOTALL)
    return unescape_xml(''.join(parts))


def get_run_text(run_xml: str) -> str:
    """Texto plano de un <w:r>."""
    parts = re.findall(r'<w:t[^>]*>(.*?)</w:t>', run_xml, re.DOTALL)
    return unescape_xml(''.join(parts))


# ---------------------------------------------------------------------------
# Reemplazo dentro de un run
# ---------------------------------------------------------------------------

def set_run_text(run_xml: str, new_text: str) -> str:
    """
    Reemplazar el contenido de texto de un <w:r>, preservando su <w:rPr>.
    Agrega xml:space="preserve" si el texto empieza o termina con espacio.
    """
    # Eliminar todos los <w:t> existentes del run
    cleaned = re.sub(r'<w:t[^>]*/>', '', run_xml)
    cleaned = re.sub(r'<w:t[^>]*>.*?</w:t>', '', cleaned, flags=re.DOTALL)

    if not new_text:
        new_t = '<w:t/>'
    elif new_text[0] == ' ' or new_text[-1] == ' ':
        new_t = f'<w:t xml:space="preserve">{escape_xml(new_text)}</w:t>'
    else:
        new_t = f'<w:t>{escape_xml(new_text)}</w:t>'

    # Insertar antes del cierre del run
    if '</w:r>' in cleaned:
        return cleaned.replace('</w:r>', f'{new_t}</w:r>', 1)
    else:
        return cleaned + new_t


# ---------------------------------------------------------------------------
# Reemplazo en un párrafo (maneja run splits)
# ---------------------------------------------------------------------------

def replace_in_paragraph(p_xml: str, old_text: str, new_text: str) -> str:
    """
    Reemplazar la primera ocurrencia de old_text en un párrafo,
    manejando correctamente el split del texto en múltiples <w:r>.

    Algoritmo:
    1. Encontrar todos los <w:r> y sus posiciones en el texto combinado.
    2. Localizar qué runs cubren [start, end) del old_text.
    3. Modificar esos runs: el primero recibe (prefijo + new_text),
       el último recibe (sufijo), los del medio quedan vacíos.
    4. Aplicar los cambios de atrás hacia adelante para no alterar
       las posiciones de string de los runs anteriores.
    """
    run_re = re.compile(r'<w:r[ >].*?</w:r>', re.DOTALL)
    run_matches = list(run_re.finditer(p_xml))

    if not run_matches:
        return p_xml

    # Construir info de cada run: texto y posición en el string combinado
    run_data = []
    pos = 0
    for m in run_matches:
        text = get_run_text(m.group(0))
        run_data.append({
            'match': m,
            'text': text,
            'comb_start': pos,
            'comb_end': pos + len(text),
        })
        pos += len(text)

    combined = ''.join(r['text'] for r in run_data)

    idx = combined.find(old_text)
    if idx == -1:
        return p_xml

    old_end = idx + len(old_text)

    # Mapeo carácter → índice de run
    char_to_run = []
    for i, r in enumerate(run_data):
        char_to_run.extend([i] * len(r['text']))

    if not char_to_run or idx >= len(char_to_run):
        return p_xml

    first_ri = char_to_run[idx]
    last_ri = char_to_run[old_end - 1] if old_end > 0 else first_ri

    # Calcular el nuevo texto para cada run involucrado
    modifications = []
    for ri in range(first_ri, last_ri + 1):
        r = run_data[ri]
        rs = r['comb_start']
        re_end = r['comb_end']

        if ri == first_ri == last_ri:
            # Todo ocurre dentro de un único run
            new_content = combined[rs:idx] + new_text + combined[old_end:re_end]
        elif ri == first_ri:
            # Prefijo del run + texto nuevo (el sufijo va al último run)
            new_content = combined[rs:idx] + new_text
        elif ri == last_ri:
            # Solo el sufijo que queda después de old_text
            new_content = combined[old_end:re_end]
        else:
            # Run intermedio, completamente consumido por old_text
            new_content = ''

        new_run = set_run_text(r['match'].group(0), new_content)
        modifications.append((r['match'].start(), r['match'].end(), new_run))

    # Aplicar de atrás hacia adelante para preservar posiciones
    result = p_xml
    for start_pos, end_pos, new_run in reversed(modifications):
        result = result[:start_pos] + new_run + result[end_pos:]

    return result


# ---------------------------------------------------------------------------
# Reemplazo en todo el documento
# ---------------------------------------------------------------------------

def replace_in_document(doc_xml: str, old_text: str, new_text: str,
                         all_occurrences: bool = True) -> str:
    """
    Reemplazar texto en todo el document.xml, manejando run splits.

    Args:
        doc_xml: Contenido completo del document.xml
        old_text: Texto a buscar (en texto plano, no XML)
        new_text: Texto de reemplazo
        all_occurrences: Si True, reemplaza todas las ocurrencias;
                         si False, solo la primera.
    """
    if not old_text:
        return doc_xml

    paragraphs = get_all_paragraphs(doc_xml)

    for p in paragraphs:
        p_text = get_paragraph_text(p)
        if old_text not in p_text:
            continue

        new_p = replace_in_paragraph(p, old_text, new_text)
        doc_xml = doc_xml.replace(p, new_p, 1)

        if not all_occurrences:
            break

        # Si el párrafo original tenía múltiples ocurrencias, seguir reemplazando
        # (replace_in_paragraph solo hace la primera por llamada)
        while old_text in get_paragraph_text(new_p):
            newer_p = replace_in_paragraph(new_p, old_text, new_text)
            doc_xml = doc_xml.replace(new_p, newer_p, 1)
            new_p = newer_p

    return doc_xml


# ---------------------------------------------------------------------------
# Búsqueda
# ---------------------------------------------------------------------------

def find_paragraphs_with_text(doc_xml: str, search_text: str,
                               case_sensitive: bool = False) -> list:
    """
    Encontrar párrafos que contienen el texto buscado.

    Returns:
        Lista de (índice, texto_plano, xml_párrafo)
    """
    results = []
    paragraphs = get_all_paragraphs(doc_xml)
    needle = search_text if case_sensitive else search_text.lower()

    for i, p in enumerate(paragraphs):
        text = get_paragraph_text(p)
        haystack = text if case_sensitive else text.lower()
        if needle in haystack:
            results.append((i, text, p))

    return results
