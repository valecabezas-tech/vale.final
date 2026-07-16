# Sistema de Confirmación de Citas — CUY5132 (Comunicaciones Unificadas, Duoc UC)

Infraestructura y código real desplegado para el caso "Clínica Regional en Modernización Digital":
sistema automatizado de confirmación de citas médicas vía llamada telefónica (Asterisk/FreePBX + AGI),
asegurado con un SBC (Kamailio, TLS, ocultamiento de topología), y un agente conversacional
en Slack orquestado con n8n + OpenRouter.

## Arquitectura

![Arquitectura cloud](docs/arquitectura.svg)

Tres instancias EC2 (AWS, us-east-1):

| Instancia | Rol | Acceso |
|---|---|---|
| PBX-ET | Asterisk / FreePBX 17 | Solo privado (aislado tras el SBC) |
| SBC-ET | Kamailio 5.7 (proxy SIP, TLS, topoh) | Público (5060/5061) |
| n8n-ET | n8n + PostgreSQL + Caddy (Docker) | Público (HTTPS) |

## Contenido del repositorio

- `pbx/` — dialplan (`extensions_custom.conf`), script AGI (`confirmar_cita.agi`),
  datos de citas (`citas.csv`), API REST de consulta (`citas_api.py` + servicio systemd),
  y la configuración PJSIP real generada por FreePBX (`pjsip-generado-freepbx.conf`,
  contraseña redactada por ser este un repositorio público).
- `sbc/` — configuración de Kamailio (`kamailio.cfg`, `tls.cfg`): proxy SIP con
  enrutamiento fijo hacia la PBX privada, TLS y ocultamiento de topología (`topoh`).
- `n8n/` — export del workflow (`workflow.json`: Slack Trigger → parseo → OpenRouter
  STT → consulta Citas API → OpenRouter Agente IA → respuesta a Slack) y una plantilla
  de credenciales (`credentials.example.json`, sin valores reales).
- `evidence/` — evidencia real de ejecución: log del AGI con capturas DTMF
  (`confirmar_cita.log`) y resultados registrados (`resultados_confirmar_cita.csv`).
- `docs/` — diagrama de arquitectura (SVG y PNG).

## Flujo de llamada

1. Paciente llama al SBC público (TLS 5061) → Kamailio reenvía a la PBX por red privada.
2. Dialplan `confirmacion-citas` invoca `confirmar_cita.agi` con el anexo del paciente.
3. El AGI locuta los datos de la cita (fecha/hora dinámica + especialidad) y captura
   la respuesta DTMF (1=Confirmar, 2=Cancelar, 3=Reagendar).
4. El resultado se registra en `resultados.csv` y se loguea.

## Flujo del agente conversacional (n8n)

1. Slack Events API dispara el webhook de n8n al recibir un mensaje o nota de voz.
2. Si es audio: se descarga desde Slack y se transcribe vía OpenRouter (`openai/gpt-audio`).
3. Se extrae el número de anexo mencionado y se consulta la Citas API (privada, solo
   accesible desde n8n vía Security Group + UFW).
4. OpenRouter (Agente IA) genera una respuesta en base al contexto de la cita.
5. n8n responde en el mismo canal de Slack.

## Seguridad implementada

- PBX sin exposición pública: Security Group solo permite tráfico desde el
  Security Group del SBC (y accesos administrativos puntuales).
- SBC como único punto de entrada público para SIP (TLS 5061) y proxy hacia la PBX.
- Ocultamiento de topología (módulo `topoh` de Kamailio): la IP privada de la PBX
  nunca se expone en los headers SIP de vuelta al cliente.
- Citas API expuesta solo en red privada (Security Group + UFW restringidos a la IP
  privada de n8n).
- n8n con HTTPS real (Let's Encrypt vía Caddy) y verificación de firma de Slack
  (signing secret) en el webhook.

## Nota

Este repositorio documenta un ambiente de laboratorio académico (AWS Academy Learner Lab)
que será eliminado al finalizar el curso. Los archivos con secretos reales
(contraseñas SIP, tokens de Slack/OpenRouter) fueron redactados o reemplazados por
plantillas de ejemplo antes de publicar.
