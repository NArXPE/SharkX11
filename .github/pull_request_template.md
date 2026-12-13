## Resumen

<!-- Qué cambia y por qué. Enlaza el issue si existe. -->

## Tipo de cambio

- [ ] Corrección de un fallo
- [ ] Función nueva
- [ ] Documentación
- [ ] Empaquetado / CI
- [ ] Refactor sin cambio de comportamiento

## Pruebas

<!-- Comandos ejecutados y resultado. Indica si probaste con hardware real. -->

- [ ] `pytest -q`
- [ ] `ruff check src tests tools`
- [ ] `mypy`
- [ ] Probado en la GUI
- [ ] Probado con el ratón real (indica receptor/cable)

## Seguridad del protocolo

- [ ] No añado escrituras a informes bloqueados (`0x07`, `0x0A`, `0x0B`, `0x0C`, `0x10`).
- [ ] Las escrituras nuevas esperan ACK y verifican por lectura cuando el firmware lo permite.
- [ ] No se escribe `0x08` sin un clic izquierdo.
- [ ] Si un cambio puede dejar el receptor sin emparejar, está documentado y requiere confirmación.

## Checklist

- [ ] Actualicé `CHANGELOG.md` si el cambio es visible para el usuario.
- [ ] Actualicé la documentación afectada.
- [ ] No incluí `dist/`, `.venv/`, cachés ni el Flatpak en el commit.
