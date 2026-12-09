# Guía del homelab: servidor de casa con DNS con bloqueo, webs privadas y VPN propia

Guía paso a paso para convertir un PC o portátil viejo con Debian en el servidor de casa:

- **DNS con bloqueo** de publicidad y rastreadores para toda la casa (AdGuard Home).
- **Webs privadas en Internet sin abrir puertos web**, con login y doble factor (Cloudflare Tunnel + Access).
- **VPN propia** para entrar en la red de casa desde fuera (WireGuard). Es lo único que abre un puerto en el router: UDP 51820.

Está escrita a partir de una instalación real, probada en un Ryzen 3 con 5,6 GiB de RAM.

## Cómo leerla

Abre [`guia-homelab.html`](guia-homelab.html) en el navegador. Para verla como página web, activa GitHub Pages en el repositorio (Settings → Pages → rama `main`, carpeta `/`) y abre `https://<tu-usuario>.github.io/<repositorio>/guia-homelab.html`.

## Fases

| Fase | Qué se monta | Tiempo |
|------|--------------|--------|
| Antes de empezar | Requisitos y tus datos | — |
| 1. Base | Firewall UFW, Docker y una carpeta por servicio | 30 min |
| 2. DNS | AdGuard Home con subida cifrada (DoH) | 40 min |
| 3. Cloudflare | Túnel saliente y login con Access + MFA | 1 h |
| 4. VPN | WireGuard con túnel dividido | 1 h |
| 5. Panel propio | Opcional: cómo separar privilegios en un panel web | — |
| 6. Red | Inventario de aparatos conectados | 20 min |

Al final hay una tabla de errores reales con su arreglo y una lista de lo que esta instalación no hace.

## Antes de pegar comandos

Los comandos no llevan IP fijas. Usan dos variables que defines una vez en cada terminal nueva:

```bash
SERVIDOR_IP=ip-de-tu-servidor
RED_CASA=red-de-tu-casa/24
```

- La IP del servidor sale con `ip -br -4 addr`.
- La red de casa sale con `ip route`: es la línea que acaba en `.0/24`.
- Cambia `tudominio.com` por tu dominio y `wlp1s0` por tu interfaz de red.

Si dejas los valores de ejemplo, los comandos fallan a propósito.

## Requisitos

- PC de 64 bits con 4 GB de RAM y SSD, con Debian 13.
- IP fija en casa (reserva DHCP en el router).
- IP pública real, sin CG-NAT, para la VPN.
- Un dominio propio con el DNS en Cloudflare (plan gratuito).

## Aviso

Haz los cambios en router, firewall y DNS de uno en uno y comprueba cada uno antes del siguiente. Fija siempre las versiones de las imágenes de Docker.
