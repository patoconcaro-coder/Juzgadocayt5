# Generador de Sentencias — Fuero CAyT CABA

## QUÉ ES ESTE PROYECTO

Sistema para adaptar sentencias judiciales modelo a nuevos casos del Fuero Contencioso Administrativo y Tributario de la Ciudad de Buenos Aires. El trabajo consiste en tomar una sentencia ya firmada por el juez y reemplazar quirúrgicamente solo los datos del nuevo expediente, sin tocar nada más.

---

## ESTRUCTURA DE CARPETAS

```
/
├── CLAUDE.md                  ← este archivo
├── requirements.txt           ← dependencias Python
├── modelos/
│   └── POLLINA.docx           ← sentencia modelo firmada (caso base)
├── casos/
│   ├── esquema_caso.json      ← plantilla para nuevos casos
│   └── algarra/               ← ejemplo de caso ya procesado
│       ├── DEMANDA.pdf
│       ├── CONTESTACION.pdf
│       ├── EXPEDIENTE.pdf
│       └── caso.json          ← datos del caso para build_sentencia.py
├── scripts/
│   ├── office/
│   │   ├── unpack.py          ← desempaquetar .docx → directorio XML
│   │   └── pack.py            ← empaquetar directorio XML → .docx
│   ├── xml_utils.py           ← manipulación XML (maneja run splits)
│   ├── inspect_modelo.py      ← ver contenido del modelo .docx
│   ├── build_sentencia.py     ← script principal: JSON → sentencia .docx
│   └── leer_pdf.py            ← extraer texto de PDFs del expediente
└── outputs/                   ← sentencias generadas
```

---

## CÓMO FUNCIONA EL FLUJO

### Lo que el usuario trae para cada caso nuevo:
1. **Demanda** (PDF) — datos del actor, cargo, rubros reclamados
2. **Contestación del GCBA** (PDF) — responde y páginas
3. **Expediente digital** (PDF) — todas las actuaciones procesales

### Lo que vos hacés:
1. Leer los tres documentos con `scripts/leer_pdf.py`
2. Inspeccionar el modelo con `scripts/inspect_modelo.py` para conocer el texto exacto
3. Crear el archivo `casos/<nombre>/caso.json` con los reemplazos
4. Ejecutar `python scripts/build_sentencia.py casos/<nombre>/caso.json`
5. El `.docx` generado queda en `outputs/`

### Flujo técnico manual (alternativo):
```bash
# 1. Desempaquetar
python scripts/office/unpack.py modelos/POLLINA.docx modelos/pollina_unpacked/

# 2. Editar word/document.xml con reemplazos
python scripts/build_sentencia.py casos/nuevo/caso.json

# 3. Reempaquetar (lo hace automáticamente build_sentencia.py)
python scripts/office/pack.py pollina_unpacked/ outputs/SENTENCIA_NUEVO.docx --original modelos/POLLINA.docx
```

---

## REGLA PRINCIPAL

La sentencia modelo es el patrón absoluto. **Solo podés cambiar:**

- Nombre del actor (con versalitas en el XML: `<w:smallCaps/>`)
- Cargo y lugar de trabajo
- Género gramatical en toda la sentencia
- Rubros reclamados (lista exacta según la demanda, ni más ni menos)
- Números de actuación (todos, según el expediente digital)
- Referencias a prueba en el considerando VI (actuaciones DGLH)
- Descripción de cada rubro en el considerando VI (según informe DGLH del expediente)
- Resumen de la contestación del GCBA (según el nuevo responde)
- Período de las diferencias salariales
- Honorarios (si surgen del expediente)

**Todo lo demás — jurisprudencia, fundamentos, estructura, estilo, extensión — queda exactamente igual al modelo.**

---

## INFORMACIÓN FALTANTE

Si un dato no surge de los documentos provistos, insertá:

```
🟨[FALTA INFORMACIÓN EN EXPEDIENTE]🟨
```

Nunca inventes ni inferas datos.

---

## MÉTODO TÉCNICO — MANIPULACIÓN DEL DOCX

Un `.docx` es un ZIP con XML adentro. El flujo es:

```bash
# 1. Desempaquetar
python3 scripts/office/unpack.py modelos/POLLINA.docx modelos/pollina_unpacked/

# 2. Editar word/document.xml con reemplazos Python
python3 scripts/build_sentencia.py casos/nuevo/caso.json

# 3. Reempaquetar
python3 scripts/office/pack.py pollina_unpacked/ outputs/SENTENCIA_NUEVO.docx --original modelos/POLLINA.docx
```

### Problema crítico del XML: texto dividido en runs

Word divide el texto en múltiples `<w:r>` (runs). No podés hacer `str.replace()` simple. `xml_utils.py` maneja esto:
1. Extrae todos los `<w:p>` con regex `r'<w:p[ >].*?</w:p>'` y flag `re.DOTALL`
2. Obtiene el texto de cada párrafo combinando todos los `<w:t>` del párrafo
3. Identifica el párrafo por su contenido combinado
4. Reemplaza quirúrgicamente solo los `<w:t>` afectados, preservando el resto del XML

### Formato del documento
- Fuente: **Palatino Linotype** en todo el documento
- Tamaño: `<w:sz w:val="20"/>` (10pt)
- Nombres de partes: `<w:smallCaps/>`
- Espaciado: `<w:spacing w:after="0" w:line="240" w:lineRule="auto"/>`
- Justificado: `<w:jc w:val="both"/>`
- Sangría primera línea: `<w:ind w:firstLine="1134"/>`

---

## DÓNDE ESTÁN CADA DATO EN EL EXPEDIENTE DIGITAL

| Dato | Dónde buscarlo |
|------|---------------|
| Actuación demanda | Primera actuación firmada por el letrado actor |
| Actuación habilitación instancia | Actuación del juzgado que ordena correr traslado |
| Actuación contestación GCBA | Firmada por Bertozzi u otro apoderado GCBA |
| Apertura a prueba / audiencia | Actuación del juzgado con "abrirse a prueba" o "audiencia preliminar" |
| Informe DGLH (prueba) | Actuación con IF-XXXX-GCABA-DGALH — contiene recibos y planillas |
| Desistimiento de prueba | Actuación firmada por letrado actor o GCBA |
| Alegatos | Actuación con "pasen autos a alegar" |
| Dictamen Fiscal | Dictamen firmado por el/la Fiscal de 1ª instancia |
| Vista Representante del Fisco | Actuación "REPRESENTANTE DEL FISCO" |
| Llamado a sentencia | Última actuación del juzgado: "pasen los autos a sentencia" |

---

## MODELO DISPONIBLE: POLLINA

**Caso:** María Angélica Pollina c/ GCBA s/ Empleo Público
**EXP:** 349846/2021-0
**Juzgado:** N°19 CAyT — Secretaría N°38

**Rubros del modelo:**
1. Adic. NR CPH/Res. A75/17 — Código 6294000
2. Suma No Rem. CPH/RES 2016 — Código 6478000
3. Incentivo Fac. Ley 2808 — código 6367000
4. Suma Fija 2020 — Código 6254000
5. Suma Porcent. A. Parit. 74/16 — código 6394000
6. Suma AP 8/2020 — Código 6255600

**Aplica a:** Agentes de la Carrera Profesional Hospitalaria (CPH) y Régimen de Residencias, Hospital General de Agudos u otros establecimientos de salud del GCBA.

**Usar este modelo cuando:** el actor es médico, profesional de la salud o residente del GCBA que reclama suplementos de la CPH con rubros similares a los listados.

---

## CHECKLIST ANTES DE ENTREGAR

- [ ] Nombre del actor en versalitas en todos los lugares
- [ ] Género gramatical consistente en toda la sentencia
- [ ] Rubros del RESULTA I = rubros de la demanda
- [ ] Rubros del CONSIDERANDO II = rubros del RESULTA I
- [ ] Rubros del CONSIDERANDO VI = exactamente los mismos (ni más ni menos)
- [ ] Rubros del FALLO punto 1 = todos los anteriores
- [ ] Todos los números de actuación del modelo reemplazados o marcados con 🟨
- [ ] Referencias a prueba corresponden al nuevo expediente
- [ ] Contestación del GCBA refleja el nuevo responde
- [ ] No quedó ningún dato residual del caso Pollina

---

## CASO DE EJEMPLO YA PROCESADO: ALGARRA

Ver `/casos/algarra/` para ver cómo se procesó el caso Andrés Adrián Algarra (EXP 115370/2021-0, Juzgado N°5 CAyT — Secretaría N°10), que tiene 9 rubros en lugar de 6 y distintas actuaciones. Sirve como referencia de cómo adaptar el modelo Pollina a un caso con más rubros.

**Rubros de Algarra (diferencia respecto a Pollina):**
- Se agregaron: Comp. Area Urgencia (6051000), Función Crítica espec. (6176100), Suplemento Certificado Especialidad (6379000)
- Se renombró: Suma Porcent. A. Parit. 7 en la demanda → Suma Porcent. A. Parit. 74/16 en el considerando VI
- No reclama: Suma AP 8/2020 (aunque figura en el expediente)

---

## PARA AGREGAR NUEVOS MODELOS

Cuando el juez firme una nueva sentencia de un tipo de caso diferente (SIMUPA, docentes, guardias, etc.):
1. Guardar el `.docx` firmado en `/modelos/`
2. Agregar una sección en este `CLAUDE.md` describiendo el modelo (caso, rubros, a qué agentes aplica)
3. En el futuro Claude usará ese modelo para casos similares

---

## USO DE LOS SCRIPTS

### Inspeccionar el modelo (para saber qué texto buscar):
```bash
python scripts/inspect_modelo.py modelos/POLLINA.docx
python scripts/inspect_modelo.py modelos/POLLINA.docx --buscar "POLLINA"
python scripts/inspect_modelo.py modelos/POLLINA.docx --parrafo 42 --xml
```

### Leer un PDF del expediente:
```bash
python scripts/leer_pdf.py casos/algarra/DEMANDA.pdf
python scripts/leer_pdf.py casos/algarra/EXPEDIENTE.pdf --paginas 1-20
python scripts/leer_pdf.py casos/algarra/EXPEDIENTE.pdf --buscar "DGLH"
```

### Generar la sentencia:
```bash
python scripts/build_sentencia.py casos/algarra/caso.json
```
