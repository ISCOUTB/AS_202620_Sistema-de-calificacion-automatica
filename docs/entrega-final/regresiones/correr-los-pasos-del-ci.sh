#!/bin/bash
# Uso: docs/entrega-final/regresiones/correr-los-pasos-del-ci.sh > salida.txt
# Los pasos del job backend-tests de .github/workflows/ci.yml, en el mismo orden, con un Redis y un
# Postgres locales en lugar de los servicios del job.
cd "$(dirname "$0")/../../../backend"
export REDIS_URL="${REDIS_URL:-redis://localhost:6379/0}"
export DATABASE_URL_PRUEBAS="${DATABASE_URL_PRUEBAS:-postgresql://postgres@localhost:5432/pruebas}"
PY="${PY:-python}"
paso() { echo; echo "### $1"; shift; ( time "$@" ) 2>&1 | grep -E "[0-9]+ passed|[0-9]+ failed|^real|^  \"ok\""  ; echo "salida: ${PIPESTATUS[0]}"; }
echo "Commit: $(git rev-parse HEAD)"
echo "Fecha: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
paso "Prueba de contrato (OpenAPI)" $PY -m pytest -v tests/test_contrato.py
paso "Escenario del segundo corte (presupuesto del proveedor de LLM)" $PY -m pytest -v tests/test_presupuesto.py tests/test_ruta_distractores.py
paso "Modos de fallo de las integraciones (S11)" $PY -m pytest -v tests/test_modos_de_fallo.py tests/test_durabilidad_recepcion.py tests/test_proveedor_llm.py tests/test_ruta_distractores.py
paso "Taller de mensajería (contrato, duplicados y reintentos)" $PY -m pytest -v tests/test_mensajeria.py
paso "Recuperación ante una interrupción (corte final)" $PY -m pytest -v tests/test_recuperacion_ante_interrupcion.py tests/test_reencolado.py
paso "Suite completa del backend" $PY -m pytest -v
paso "Prueba de humo de punta a punta (API y worker como procesos)" $PY -m herramientas.prueba_de_humo --local --redis-del-entorno
