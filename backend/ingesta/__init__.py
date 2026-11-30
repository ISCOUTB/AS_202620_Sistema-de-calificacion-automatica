"""
Responsabilidad: Recepción y validación de archivos escaneados (individual o en lote), encolado del procesamiento y reencolado de lo que quedó pendiente.
Requisitos: RF-01
Importa: infraestructura, identidad
"""

from ingesta.presupuesto import (
    HOJAS_POR_LOTE,
    MB_POR_DIA,
    CargaDiariaAgotada,
    EstadoDelPresupuestoDeCarga,
    LoteDemasiadoGrande,
    LoteFueraDePresupuesto,
    PresupuestoDeCarga,
)
from ingesta.recepcion import (
    EXTENSIONES_ACEPTADAS,
    TAMANO_MAXIMO_DE_UNA_HOJA_BYTES,
    motivo_de_rechazo,
    recibir_lote,
)
from ingesta.reencolado import PENDIENTES_POR_PASADA, Reencolado, reencolar_pendientes

# Interfaz pública del módulo. Quien use `ingesta` importa de aquí y no de sus archivos
# internos: `recepcion.py` y `presupuesto.py` pueden reorganizarse sin romper a nadie mientras
# estos nombres sigan significando lo mismo.
__all__ = [
    "recibir_lote",
    "reencolar_pendientes",
    "Reencolado",
    "PENDIENTES_POR_PASADA",
    "motivo_de_rechazo",
    "EXTENSIONES_ACEPTADAS",
    "TAMANO_MAXIMO_DE_UNA_HOJA_BYTES",
    "PresupuestoDeCarga",
    "EstadoDelPresupuestoDeCarga",
    "LoteFueraDePresupuesto",
    "LoteDemasiadoGrande",
    "CargaDiariaAgotada",
    "HOJAS_POR_LOTE",
    "MB_POR_DIA",
]
