# json-contract-lab

Auditor **offline-first** de contratos JSON en Python puro (cero dependencias externas) con trazabilidad criptográfica **SHA-256**, validación recursiva defensiva y generación de reportes en consola, JSON y dashboard HTML *glassmorphic*.

## Características principales

- **Cero dependencias externas:** implementado íntegramente con la biblioteca estándar de Python 3.10+.
- **Auditoría SHA-256:** calcula la huella criptográfica del archivo de datos, del contrato, del resultado sellado y de cada archivo de reporte exportado.
- **Programación defensiva:** valida rutas vacías, archivos vacíos, codificación UTF-8, JSON malformado y diferencia estrictamente `boolean` de `integer` en Python.
- **Inferencia automática:** genera contratos base versionados a partir de muestras JSON reales.
- **Reportes múltiples:** salida legible en terminal, JSON determinista y dashboard HTML *glassmorphic* 100% autocontenido (sin fuentes ni scripts externos).

## Estructura del proyecto

~~~text
json-contract-lab/
├── samples/
│   ├── orders_contract.json
│   ├── orders_valid.json
│   └── orders_broken.json
├── src/json_contract_lab/
│   ├── cli.py
│   ├── engine.py
│   ├── errors.py
│   ├── hasher.py
│   ├── inference.py
│   ├── loader.py
│   ├── scorer.py
│   ├── type_checker.py
│   ├── validator.py
│   └── reporters/
│       ├── console_reporter.py
│       ├── html_reporter.py
│       └── json_reporter.py
└── tests/
    └── test_contract_lab.py
~~~

## Uso rápido desde terminal

### 1. Auditar un archivo JSON contra un contrato

~~~bash
PYTHONPATH=src python3 -m json_contract_lab audit \
  --data samples/orders_valid.json \
  --contract samples/orders_contract.json \
  --json-out reports/orders_audit.json \
  --html-out reports/orders_audit.html
~~~

### 2. Probar detección de desviaciones

~~~bash
PYTHONPATH=src python3 -m json_contract_lab audit \
  --data samples/orders_broken.json \
  --contract samples/orders_contract.json \
  --html-out reports/broken_audit.html
~~~

### 3. Inferir un contrato desde una muestra

~~~bash
PYTHONPATH=src python3 -m json_contract_lab infer \
  --data samples/orders_valid.json \
  --out reports/inferred_contract.json \
  --name orders-inferred
~~~

### 4. Ejecutar la suite de pruebas

~~~bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
~~~

## Códigos de salida de la CLI

| Código | Significado |
| :---: | :--- |
| `0` | Auditoría aprobada (`PASS`) o `WARN` sin `--strict`, o inferencia completada |
| `1` | Auditoría fallida (`FAIL`) o `WARN` con bandera `--strict` |
| `2` | Error controlado de entrada (ruta inválida, archivo vacío, JSON o contrato roto) |
