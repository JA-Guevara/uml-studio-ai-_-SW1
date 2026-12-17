# ADR-013 - Edición contextual y contrato de intercambio EA

- Fecha: 2026-12-17
- Estado: aceptada para implementación; compatibilidad externa pendiente de validación.
- Extiende ADR-007.

## Contexto
Los dos parciales ya contemplaban edición de miembros desde el lienzo. El menú de intercambio anidado perdía el dataset del editor y el XMI necesitaba reflejar las referencias del formato histórico, no solo pasar un roundtrip del mismo serializador.

## Decisión
Mantener SVG/Alpine y el modelo UML de Django. Separar el formulario contextual de clase en un componente Alpine con borrador privado; al aceptar usa la revisión, historial y guardado del editor principal, y rechaza cambios incompatibles observados durante la edición. Capturar las rutas Django en la raíz del editor para que los menús anidados no dependan de su propio dataset.

Para intercambio, conservar XMI 1.1 con dialecto EA de la referencia del segundo parcial: GUID de paquete/modelo/diagrama y elementos por espacio de nombres del diagrama, referencias de tipos y conectores, geometría y datos de clase asociativa. Mantener tags de extensión para datos que no correspondan directamente al intercambio UML 1.3. No presentar el JSON interno como formato EA.

## Consecuencias
- Menor acoplamiento a los menús y sin nuevo pipeline frontend.
- Cancelar una edición de clase no modifica el modelo. El guardado sigue pasando por los controles del servidor.
- Ante guardado pendiente/conflicto, no exportar un modelo obsoleto.
- El XML histórico y las pruebas propias no bastan para demostrar compatibilidad con todas las versiones de EA ni la representación de todos los tags de extensión. Es necesaria la prueba real descrita en 09-integracion-parciales-lienzo.md.
