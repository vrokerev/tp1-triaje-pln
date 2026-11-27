# Diferencias entre Diseño (OE2) e Implementación (OE3)

1. **Almacenamiento de objetos (HU-09)**: El diseño contempla Azure Blob Storage; la implementación está verificada con **Azurite** (emulador local compatible con el SDK), quedando pendiente la prueba contra Azure Blob cloud.
2. **Despliegue**: Local vía Docker Compose + Uvicorn/Vite; despliegue productivo en Azure pendiente.
3. **Propuesta PLN**: Se utiliza Microsoft Foundry (`Phi-4-mini-instruct`) según la propuesta vigente (no BETO).
