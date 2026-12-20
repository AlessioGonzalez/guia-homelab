# Guía del homelab: servidor de casa con DNS con bloqueo, webs privadas y VPN propia

**[Leer la guía →](https://alessiogonzalez.github.io/guia-homelab/guia-homelab.html)**

Guía paso a paso para convertir un PC o portátil viejo con Debian en el servidor de casa:

- **DNS con bloqueo** de publicidad y rastreadores para toda la casa (AdGuard Home).
- **Webs privadas en Internet sin abrir puertos web**, con login y doble factor (Cloudflare Tunnel + Access).
- **VPN propia** para entrar en la red de casa desde fuera (WireGuard). Es lo único que abre un puerto en el router: UDP 51820.

Está escrita a partir de una instalación real, probada en un Ryzen 3 con 5,6 GiB de RAM.

## Fases

| Fase | Qué se monta | Tiempo |
|------|--------------|--------|
| Antes de empezar | Requisitos y tus datos | — |
| 1. Base | SSH solo con clave, actualizaciones automáticas, firewall UFW, Docker y Dockge | 45 min |
| 2. DNS | AdGuard Home con subida cifrada (DoH) | 40 min |
| 3. Cloudflare | Túnel saliente y login con Access + MFA | 1 h |
| 4. VPN | WireGuard con túnel dividido y DNS dinámico | 1 h |
| 5. Panel propio | Opcional: cómo separar privilegios en un panel web | — |
| 6. Red | Inventario de aparatos conectados | 20 min |
| 7. Copias | Copia diaria fuera del disco, restauración y actualizaciones | 30 min |

Al final hay una tabla de errores reales con su arreglo, lo que esta instalación no hace y qué hacer si tu operador usa CG-NAT.

## Cómo se usa la página

- **Tus datos.** En «Antes de empezar» escribes la IP del servidor, la red de casa, la interfaz, tu dominio y tu usuario. Todos los comandos se actualizan con tus valores. Se guardan solo en tu navegador (`localStorage`); el botón «Borrar mis datos» los quita.
- **Copiar.** Cada bloque tiene un botón que copia el comando ya con tus datos y sin las líneas de comentario.
- **Progreso.** Al pasar la comprobación de cada fase, márcala como hecha. El índice muestra cuáles llevas.
- **Imprimir.** La página tiene estilo de impresión en claro, por si la quieres en papel o en PDF.

Los comandos siguen usando dos variables de shell, `SERVIDOR_IP` y `RED_CASA`, que pegas una vez en cada terminal nueva. Si dejas los valores de ejemplo, los comandos fallan a propósito.

## Requisitos

- PC de 64 bits con 4 GB de RAM y SSD, con Debian 13.
- IP fija en casa (reserva DHCP en el router).
- IP pública real, sin CG-NAT, para la VPN.
- Un dominio propio con el DNS en Cloudflare (plan gratuito).

## Aviso

Haz los cambios en router, firewall y DNS de uno en uno y comprueba cada uno antes del siguiente. Fija siempre las versiones de las imágenes de Docker.

## Estructura del repositorio

| Archivo | Para qué |
|---------|----------|
| `guia-homelab.html` | La guía: una sola página, sin dependencias salvo las fuentes |
| `index.html` | Redirige la raíz de GitHub Pages a la guía |
| `scripts/verificar.py` | Comprueba enlaces internos, sintaxis de los comandos (`bash -n`), YAML y versiones fijas de las imágenes, sin ejecutar nada |
| `.github/workflows/verificar.yml` | Ejecuta el verificador en cada push y pull request |

Para comprobar la guía en local:

```bash
pip install pyyaml   # opcional, para validar el YAML
python3 scripts/verificar.py
```

## Contribuir

¿Un paso que falla, una versión antigua o una mejora? Abre un [issue](https://github.com/AlessioGonzalez/guia-homelab/issues) o un pull request. Indica tu versión de Debian y el comando exacto con su salida.

## Revisiones

- **6 (diciembre de 2026).** SSH solo con clave y actualizaciones automáticas; instalación de Docker y Dockge con sus comandos; reglas de UFW para SSH por la VPN; token del túnel sin pasar por el historial; DNS dinámico para la VPN; nueva fase 7 de copias y mantenimiento; alternativas con CG-NAT; formulario de datos, progreso y estilo de impresión; verificador automático.
- **5 (diciembre de 2026).** Primera versión pública.

## Licencia

[CC0 1.0](LICENSE): dominio público. Úsala, cópiala y adáptala sin pedir permiso.
