# Auditor Médico · Formatos para cargar material

Este archivo explica qué material puede recibir la app y cómo cargarlo. Sirve para dos cosas:

1. **Cargarlo en la app** (Biblioteca → Antecedentes o Tecnologías (ETS)). Queda solo en el navegador de ese equipo.
2. **Subirlo a Claude para seguir desarrollando la app.** Si en una conversación aparece un archivo con alguno de estos nombres, es material para Auditor Médico (repo `gpereira-ucip/auditor-ac`) y se trata como se indica acá.

> **Privacidad.** El repositorio es PÚBLICO. Nunca se suben al repo resoluciones reales, nombres, DNI, números de afiliado ni casillas de la empresa. El material real se carga **en la app** (vive en el navegador) o se usa en una conversación con Claude para *diseñar reglas*, y al repo solo pasan reglas generales o ejemplos inventados.

---

## 1. Resoluciones previas (antecedentes)

Nombre sugerido del archivo: `antecedentes-<lugar>-<año>.csv` (o `.json`, `.txt`, `.pdf`).

### Planilla (.csv recomendado)

Separador `;` (también acepta `,` o tabulación). Primera fila con los encabezados; el orden no importa y los acentos tampoco.

| Columna | Obligatoria | Qué va |
|---|---|---|
| `fecha` | sí | Fecha de la resolución (`dd/mm/aaaa` o `aaaa-mm-dd`). Sin fecha no se puede saber si la norma cambió después. |
| `medicamento` | sí | Principio activo (mejor que la marca). También acepta `droga`, `principio activo`, `producto`, `pedido`. |
| `diagnostico` | recomendable | Diagnóstico (también `dx`). |
| `edad` | opcional | «7 meses», «12 años». |
| `sentido` | sí | Autorizo / Autorizo con condiciones / Solicito información / No autorizo (o `AUT`, `PAR`, `INF`, `NEG`). También acepta `resolución`, `dictamen`, `resultado`, `decisión`. |
| `fundamento` | recomendable | Motivo o análisis (también `motivo`, `observaciones`). |
| `normas` | recomendable | Normas citadas, como se escribieron («Ley 27.305», «Res. 1200/2012»…). La app las reconoce para controlar la vigencia. |

Ejemplo (inventado):

```
fecha;medicamento;diagnostico;edad;sentido;fundamento;normas
15/03/2025;omalizumab;asma grave alérgica;12 años;Autorizo con condiciones;Control del asma y eosinófilos documentados, reevaluar a 6 meses;PMO Res. 201/2002
```

La app tiene el botón **«Copiar planilla modelo»** con este encabezado.

### JSON

Un arreglo de objetos con las mismas claves (`fecha`, `medicamento`, `diagnostico`, `edad`, `sentido`, `fundamento`, `normas`), o `{ "antecedentes": [ ... ] }`.

### Texto o PDF

Varios dictámenes en un solo archivo, separados por una línea con `---` (o dos líneas en blanco). La app busca en cada bloque la fecha, el medicamento («Se solicita…»), el diagnóstico («Dx:»), el sentido (una línea «Dictamen: …» o las palabras autorizo / no autorizo / solicito información) y las normas citadas.

### Qué hace la app al importarlas

- Quita nombres después de «Paciente:», DNI, números largos (afiliado) y correos.
- Las muestra como **antecedentes parecidos** cuando el caso nuevo tiene el mismo medicamento, el mismo tipo de pedido o un diagnóstico parecido, con el recuento por sentido.
- **Vigencia normativa:** si un antecedente cita una norma reemplazada (hoy: Res. SSSalud 1200/2012 → SURGE, Res. SSSalud 731/2023, desde el 01/04/2023), lo marca «ya no corre». Si la resolución es anterior a una norma que hoy rige para ese tipo de pedido (por ejemplo, la Ley 27.305 en leches o el esquema de nirsevimab 2026 en VSR), avisa «revisá si el criterio sigue valiendo».

Para sumar más normas con fecha de vigencia o reemplazos: `NORM_DESDE` y `NORM_HIST` en `src.html`, siempre verificadas en el Boletín Oficial o en argentina.gob.ar y anotadas en «Fuentes verificadas» de PROYECTO.md.

---

## 2. Evaluaciones de tecnologías sanitarias (ETS)

Nombre sugerido: `ets-<organismo>-<tecnologia>-<año>.pdf` (por ejemplo, `ets-conetec-omalizumab-2025.pdf`).

- **PDF o texto** del informe (CONETEC, IECS, NICE, CADTH u otro). La app saca título, organismo, fecha, tecnologías y la frase de la recomendación; dentro de Claude, Claude completa esos campos. Los PDF escaneados conviene pegarlos como texto.
- **JSON** (para cargar muchos juntos): arreglo de objetos con `titulo`, `organismo`, `fecha`, `tecnologia`, `indicacion`, `recomendacion`, `url` y opcionalmente `texto`.

La app cruza cada informe con el medicamento del caso y lo ofrece en «Resolución sugerida», con el botón «Sumar a la evidencia».

Fuente oficial argentina: https://www.argentina.gob.ar/salud/conetec

---

## 3. Normativa nueva o modificada

Nombre sugerido: `normativa-<numero>-<año>.pdf`. Antes de cargarla en la app, se verifica en el Boletín Oficial o en argentina.gob.ar (número, fecha de publicación, desde cuándo rige y qué reemplaza) y se anota en PROYECTO.md. Después se suma a `NORMAS` (con `NORM_DESDE`) y, si reemplaza otra, a `NORM_HIST`.

---

## 4. Documentos del caso (lo que llega todos los días)

En la pantalla Caso se pueden soltar **varios archivos juntos**: PDF con texto, PDF escaneados, fotos (también manuscritas) y texto. Cada uno pasa a texto y se une en el caso con un encabezado `── nombre del archivo ──`.

- PDF con texto: se lee en la app (necesita internet una vez para cargar el lector).
- Fotos y PDF escaneados: los transcribe Claude (la app abierta dentro de Claude). Lo dudoso queda como `[¿lectura?]` y lo ilegible como `[ilegible]`; el botón «Revisar dudas» va de una a otra para corregirlas antes de resolver.
- Después, **«Leer y resolver»** arma la ficha, la plantilla, la evidencia, los antecedentes, las ETS y la resolución sugerida.
