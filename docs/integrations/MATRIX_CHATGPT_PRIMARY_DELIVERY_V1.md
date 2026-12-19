# MATRIX-LAB — Canal principal de presentación ChatGPT

Estado: IMPLEMENTADO EN POLÍTICA; sujeto a prueba física del flujo de supervisión.
Rama: `repair/cor09-world-pipeline`

## Decisión

ChatGPT en esta conversación es el canal principal para presentar señales MATRIX que ya hayan superado toda la certificación. Telegram queda en modo sombra: se conserva su código, historial y capacidad de auditoría, pero no puede emitir señales.

ChatGPT como conversación no es por sí mismo un servicio de notificaciones espontáneas. La presentación ocurre cuando el usuario consulta/abre la conversación. Cualquier aviso proactivo requiere una automatización separada, autorizada y probada; no se presume que exista.

## Secuencia obligatoria

1. Capturar datos auténticos y actuales.
2. Conciliar identidad exacta del evento y hora de inicio.
3. Validar variables históricas y elegibilidad del mercado.
4. Calcular P_MATRIX PIT y congelarla antes del inicio.
5. Solo después consultar y congelar cuotas auténticas.
6. Exigir cuota decimal estrictamente superior a 1,50 y EV positivo.
7. Aplicar todos los controles de calidad, riesgo y duplicados.
8. Presentar en ChatGPT únicamente las señales autorizadas y su evidencia.

## Reglas que no cambian

- No alterar modelos calibrados ni probabilidades congeladas.
- No usar cuotas para construir P_MATRIX.
- No convertir datos ausentes en cero.
- No hacer backfill posterior al inicio.
- No rebajar controles para forzar señales.
- Liquidación solo con resultado FINAL.
- Dinero real permanece BLOQUEADO; apuestas automáticas desactivadas.
- Mantener los 30 mercados de fútbol, 12 de tenis y los bloques Hard, Clay y Live.

## Telegram en sombra

El ejecutor de señales de Telegram debe finalizar antes de cualquier envío y producir
`evidence/notifications/telegram/MATRIX_TELEGRAM_CHANNEL_SHADOW_LAST.json`.
Los procesos independientes de supervisión y auditoría pueden continuar. No se borran
tokens, código, historiales ni evidencias.

## Prueba física requerida

El flujo de supervisión debe producir evidencia con:
- `status=PASS_TELEGRAM_SIGNAL_DISPATCH_DISABLED`
- `messages_sent=0`
- `telegram_signal_delivery_enabled=false`
- `signal_certification_changed=false`
- `full_signal_pipeline_certified=false`

Un PASS de esta política solo certifica el cambio de canal y el bloqueo de envíos
Telegram. No certifica partidos, P_MATRIX, cuotas, señales verdes ni alertas proactivas
de ChatGPT.
