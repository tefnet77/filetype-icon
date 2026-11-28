"""Traducciones: catálogos por idioma y vuelta al español.

No necesita pantalla. Ejecutar: python3 tests/test_i18n.py
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from filetypeicon import i18n  # noqa: E402

ESPERADO = {
    "es": ("Aplicar", "Cambiar icono"),
    "en": ("Apply", "Change icon"),
    "fr": ("Appliquer", "Changer l'icône"),
    "de": ("Anwenden", "Symbol ändern"),
    "pt": ("Aplicar", "Mudar ícone"),
    "it": ("Applica", "Cambia icona"),
}


def cargar(idioma):
    """Carga el catálogo en un proceso limpio: así no hay caché de gettext."""
    codigo = (
        "import sys; sys.path.insert(0, %r)\n"
        "from filetypeicon import i18n\n"
        "print(i18n.setup())\n"
        "print(i18n._('Aplicar'))\n"
        "print(i18n._('Cambiar icono'))\n" % ROOT)
    env = dict(os.environ)
    env.pop("LC_ALL", None)
    env.pop("LC_MESSAGES", None)
    env["LANGUAGE"] = idioma
    salida = subprocess.run([sys.executable, "-c", codigo], env=env,
                            capture_output=True, text=True, timeout=60)
    if salida.returncode != 0:
        return None, salida.stderr.strip()
    return salida.stdout.strip().splitlines(), None


estado = {}
for idioma in ESPERADO:
    lineas, error = cargar(idioma)
    estado[idioma] = (lineas, error)

# idioma sin catálogo -> inglés por defecto
lineas_raro, _ = cargar("xx")
estado["xx"] = (lineas_raro, None)
# español pedido explícitamente -> textos originales
lineas_es, _ = cargar("es_ES")
estado["es_ES"] = (lineas_es, None)

fallos = []
for idioma, esperado in ESPERADO.items():
    lineas, error = estado[idioma]
    if error:
        fallos.append(f"{idioma}: {error}")
        continue
    detectado, aplicar, titulo = lineas[0], lineas[1], lineas[2]
    if (aplicar, titulo) != esperado:
        fallos.append(f"{idioma}: esperaba {esperado}, obtuve {(aplicar, titulo)}")
    if idioma != "es" and detectado != idioma:
        fallos.append(f"{idioma}: idioma detectado {detectado}")

# Sin catálogo debe caer al inglés
if estado["xx"][0] and estado["xx"][0][1] != "Apply":
    fallos.append(f"xx: debería caer a inglés y dio {estado['xx'][0][1]}")
if estado["xx"][0] and estado["xx"][0][0] != "en":
    fallos.append(f"xx: idioma detectado {estado['xx'][0][0]}, esperaba en")

# Pedir español debe dar los textos originales
if estado["es_ES"][0] and estado["es_ES"][0][1] != "Aplicar":
    fallos.append(f"es_ES: debería dar español y dio {estado['es_ES'][0][1]}")

# Los .po no deben estar vacíos y los .mo deben existir
for idioma in ("en", "fr", "de", "pt", "it"):
    po = os.path.join(ROOT, "po", f"{idioma}.po")
    mo = os.path.join(ROOT, "locale", idioma, "LC_MESSAGES",
                      "filetype-icon.mo")
    if not os.path.exists(po) or os.path.getsize(po) < 500:
        fallos.append(f"{idioma}: falta po/{idioma}.po o está vacío")
    if not os.path.exists(mo):
        fallos.append(f"{idioma}: falta el catálogo compilado {mo}")

# La versión de la app aparece en el nombre del AppImage: comprobación suave
print("idiomas probados:", ", ".join(ESPERADO))
for idioma in ("en", "fr", "de"):
    print(f"  {idioma}:", estado[idioma][0][:3] if estado[idioma][0] else "ERROR")
print("sin catálogo (xx) ->", estado["xx"][0][1] if estado["xx"][0] else "ERROR")

if fallos:
    for fallo in fallos:
        print("FALLO:", fallo)
    print("RESULTADO: FALLO")
    sys.exit(1)
print("RESULTADO: OK")
