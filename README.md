# Auditor Médico

Herramienta de apoyo para auditoría médica de **medicamentos de alto costo** (Argentina): lee el caso, arma la ficha y la documentación faltante, propone el dictamen con su encuadre normativo, prepara el correo con destinatarios explicados y lo lee en voz alta.

- Usar en línea: https://gpereira-ucip.github.io/auditor-ac/
- Cómo cargar resoluciones previas, informes de evaluación de tecnologías y normativa: [FORMATOS.md](FORMATOS.md)
- Descargar: `index.html` (un solo archivo, funciona sin conexión).
- Los casos se guardan solo en el navegador del equipo. No cargar datos de pacientes en este repositorio.

App «Auditor Médico». Realizado por **Gonzalo Gabriel Pereira**. El dictamen es siempre del auditor; la app no reemplaza la norma original ni la normativa interna de la financiadora.

## Desarrollo
- Editar `src.html` y compilar con `python3 build.py` (genera `index.html` con el nomenclador de `nn.json`).
- Probar: `python3 tests.py index.html`.
- Reglas, estado y registro: `PROYECTO.md`. Plan: `MEJORAS.md`.
