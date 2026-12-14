# Reglas del escenario (hard rules)

Estas reglas se fijan ANTES de recolectar. Claude no puede saltarlas; solo la usuaria puede cambiarlas, y el cambio queda en la bitácora.

1. **Tope de gasto en Apify por escenario:** US$ ____ (también en parametros.json → presupuesto_max_usd). Ninguna ejecución empieza sin autorización explícita con el costo estimado a la vista.
2. **Autorización por fase:** recolección, descarga, transcripción, análisis, reporte. Cada una requiere un "sí".
3. **Solo contenido público.** No se intentan perfiles privados ni contenido tras login.
4. **Datos originales intactos.** `01_crudo/` no se edita ni se borra. Borrar datos es decisión de la usuaria.
5. **Personas privadas:** no se nombran en reportes; se agregan o seudonimizan. Personas públicas sí.
6. **Máximo 5 subagentes**, cada uno con su lote y su carpeta de salida.
7. **Ningún número sin fuente:** todo dato del reporte sale de resumen.json, la bitácora o la auditoría.
8. **Nada se publica ni se comparte** fuera del PC sin que la usuaria lo pida.
9. Reglas adicionales de este escenario:
   -
