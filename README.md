# Monolog

Wrapper de logging para Python inspirado na interface do [Monolog PHP](https://github.com/Seldaek/monolog). Oferece handlers para disparar logs para S3, enviar alertas via SES e notificações via Discord, além de formatters e processors extensíveis.

## Instalacao

```bash
uv add git+https://github.com/kaueleal/monolog.git
```

Requer **Python 3.12+**. Sem dependencias obrigatorias — boto3 so e necessario se usar `S3Handler` ou `SESHandler`.

## Quick Start

```python
from monolog import Logger, StreamHandler, FileHandler

logger = Logger("app")
logger.push_handler(StreamHandler(log_level=Logger.DEBUG))
logger.push_handler(FileHandler("./app.log", log_level=Logger.WARNING))

logger.info("Servidor iniciado", {"port": 8080})
logger.error("Falha na conexao", {"service": "redis", "retries": 3})
```

Saida:

```
[2026-04-06 15:00:00] app.INFO: Servidor iniciado {"port": 8080}
[2026-04-06 15:00:00] app.ERROR: Falha na conexao {"service": "redis", "retries": 3}
```

## Niveis

Compativeis com o Monolog PHP:

| Nivel | Valor | Metodo |
|---|---|---|
| DEBUG | 100 | `logger.debug()` |
| INFO | 200 | `logger.info()` |
| NOTICE | 250 | `logger.notice()` |
| WARNING | 300 | `logger.warning()` |
| ERROR | 400 | `logger.error()` |
| CRITICAL | 500 | `logger.critical()` |
| ALERT | 550 | `logger.alert()` |
| EMERGENCY | 600 | `logger.emergency()` |

## Context e Extra

Mesma semantica do Monolog PHP:

- **context** — segundo argumento posicional. Dados do chamador sobre o evento.
- **extra** — keyword argument. Reservado para dados injetados por processors.

```python
logger.info("User login", {"user_id": 42})                          # context
logger.info("User login", {"user_id": 42}, extra={"pid": 1234})     # context + extra
```

## Timezone

```python
from monolog import Logger

# Timezone local (default)
logger = Logger("app")

# Timezone por string
logger = Logger("app", timezone="America/Sao_Paulo")

# Timezone por ZoneInfo
from zoneinfo import ZoneInfo
logger = Logger("app", timezone=ZoneInfo("UTC"))
```

O timezone e aplicado nos timestamps de todos os formatters.

## Handlers

### StreamHandler

Escreve em qualquer stream (stdout, stderr, etc).

```python
from monolog import Logger, StreamHandler

logger = Logger("app")
logger.push_handler(StreamHandler(log_level=Logger.DEBUG))          # stdout (default)
logger.push_handler(StreamHandler(stream=sys.stderr, log_level=Logger.ERROR))
```

### FileHandler

Escreve em arquivo.

```python
from monolog import Logger, FileHandler

logger = Logger("app")
logger.push_handler(FileHandler("./app.log", log_level=Logger.WARNING))
```

### BufferHandler

Acumula records em memoria e despacha em batch para outro handler.

```python
from monolog import Logger, StreamHandler, BufferHandler

stream = StreamHandler(log_level=Logger.DEBUG)
buffer = BufferHandler(stream, buffer_limit=50)  # flush a cada 50 records

logger = Logger("app")
logger.push_handler(buffer)

# Records acumulam...
logger.info("msg1")
logger.info("msg2")

# Flush manual (tambem faz flush automatico no shutdown e ao atingir o limite)
buffer.flush()
```

| Parametro | Default | Descricao |
|---|---|---|
| `handler` | — | Handler destino |
| `buffer_limit` | `0` | Limite do buffer (0 = sem limite, flush so no shutdown/manual) |
| `flush_on_overflow` | `True` | `True` = flush ao atingir limite. `False` = descarta o mais antigo |

### S3Handler

Upload de logs para o Amazon S3 em batch. Formato NDJSON.

```python
from monolog import Logger, S3Handler

logger = Logger("app")
logger.push_handler(S3Handler(
    bucket="my-logs-bucket",
    prefix="app-logs",          # -> app-logs/2026/04/06/15-30-00_a1b2c3d4.log
    buffer_limit=50,
    region="us-east-1",
    log_level=Logger.WARNING,
))
```

| Parametro | Default | Descricao |
|---|---|---|
| `bucket` | — | Nome do bucket S3 |
| `prefix` | `"logs"` | Prefixo da key (organizado por data automaticamente) |
| `buffer_limit` | `50` | Flush a cada N records |
| `region` | `None` | Regiao AWS |
| `client` | `None` | Client boto3 custom (para config avancada ou testes) |

Requer `boto3`: `uv add boto3`

### SESHandler

Envia alertas por email via Amazon SES. Ideal para niveis criticos.

```python
from monolog import Logger, SESHandler

logger = Logger("api")
logger.push_handler(SESHandler(
    from_email="alerts@myapp.com",
    to_emails=["team@myapp.com", "oncall@myapp.com"],
    subject="[{level}] {channel}: {message}",
    log_level=Logger.CRITICAL,       # default
    buffer_limit=1,                  # envia imediatamente (default)
    region="us-east-1",
))

logger.critical("Database down", {"host": "db-01"})
# -> Email HTML enviado via SES
```

| Parametro | Default | Descricao |
|---|---|---|
| `from_email` | — | Remetente (deve ser verificado no SES) |
| `to_emails` | — | Lista de destinatarios |
| `subject` | `"[{level}] {channel}"` | Template do assunto (`{level}`, `{channel}`, `{message}`) |
| `log_level` | `500` (CRITICAL) | Nivel minimo |
| `buffer_limit` | `1` | 1 = envia imediatamente. 0 = acumula ate flush |

Requer `boto3`: `uv add boto3`

### DiscordWebhookHandler

Envia notificacoes via webhook do Discord com embeds coloridos por nivel.

```python
from monolog import Logger, DiscordWebhookHandler

logger = Logger("api")
logger.push_handler(DiscordWebhookHandler(
    webhook_url="https://discord.com/api/webhooks/{id}/{token}",
    log_level=Logger.WARNING,        # default
    username="AlertBot",
    avatar_url="https://example.com/bot.png",
))

logger.error("Connection failed", {"service": "redis"})
```

| Parametro | Default | Descricao |
|---|---|---|
| `webhook_url` | — | URL do webhook do Discord |
| `log_level` | `300` (WARNING) | Nivel minimo |
| `buffer_limit` | `1` | 1 = envia imediatamente |
| `username` | `None` | Nome do bot no Discord |
| `avatar_url` | `None` | Avatar do bot |

Sem dependencias externas — usa `urllib.request` da stdlib. Respeita o limite de 10 embeds por mensagem do Discord automaticamente.

## Bubble (Propagacao)

Todos os handlers suportam `bubble`. Quando `False`, o record para naquele handler e nao propaga para os seguintes:

```python
from monolog import Logger, StreamHandler, SESHandler

logger = Logger("app")

# SES captura CRITICAL e para (bubble=False) — nao vai pro stdout
logger.push_handler(SESHandler(..., bubble=False))
logger.push_handler(StreamHandler(log_level=Logger.DEBUG))

logger.critical("DB down")   # so SES recebe
logger.info("Request ok")    # so StreamHandler recebe (SES nao aceita INFO)
```

Default: `bubble=True` (propaga para todos).

## Formatters

### LineFormatter (default)

```
[2026-04-06 15:00:00] app.ERROR: Falha {"service": "redis"} {"pid": 1234}
```

### JsonFormatter

```json
{"message": "Falha", "context": {"service": "redis"}, "level": 400, "level_name": "ERROR", "channel": "app", "datetime": "2026-04-06 15:00:00", "extra": {"pid": 1234}}
```

### HtmlFormatter

Tabela HTML colorida por nivel. Ideal para emails (usado por default no `SESHandler`).

### Uso

O Logger aplica `LineFormatter` automaticamente. Para usar outro:

```python
from monolog import Logger, StreamHandler, JsonFormatter

handler = StreamHandler(log_level=Logger.DEBUG)
handler.setFormatter(JsonFormatter())

logger = Logger("app")
logger.push_handler(handler)  # respeita o JsonFormatter
```

### Formatter customizado

Estenda `logging.Formatter` e acesse `record._context` e `record._extra`:

```python
import logging

class MeuFormatter(logging.Formatter):
    def format(self, record):
        context = getattr(record, "_context", {})
        extra = getattr(record, "_extra", {})
        return f"{record.levelname}: {record.getMessage()} | ctx={context} | extra={extra}"
```

## Processors

Processors sao callables que enriquecem automaticamente todo log record. Injetam dados no `extra` sem precisar repeti-los em cada chamada.

```python
from monolog import (
    Logger, StreamHandler,
    MemoryUsageProcessor, ProcessIdProcessor,
    HostnameProcessor, GitProcessor, UidProcessor,
)

logger = Logger("app")
logger.push_handler(StreamHandler(log_level=Logger.DEBUG))

logger.push_processor(MemoryUsageProcessor())
logger.push_processor(ProcessIdProcessor())
logger.push_processor(HostnameProcessor())
logger.push_processor(GitProcessor())
logger.push_processor(UidProcessor())

logger.info("Request handled")
# [2026-04-06 15:00:00] app.INFO: Request handled {"memory_usage": "20.02 MB", "process_id": 1234, "hostname": "server-01", "git": {"branch": "main", "commit": "a1b2c3d"}, "uid": "5ac6ee5"}
```

| Processor | Extra key | Descricao |
|---|---|---|
| `MemoryUsageProcessor()` | `memory_usage` | Uso de memoria (`"20.02 MB"` ou bytes com `formatted=False`) |
| `ProcessIdProcessor()` | `process_id` | PID do processo |
| `HostnameProcessor()` | `hostname` | Nome da maquina (cached) |
| `GitProcessor()` | `git` | Branch e commit hash (cached, silencia se nao for repo git) |
| `UidProcessor(length=7)` | `uid` | ID unico por instancia. `reset()` gera novo |

### Processor customizado

Qualquer callable que recebe o record (dict) e retorna o record:

```python
# Funcao
def add_request_id(record):
    record["extra"]["request_id"] = "abc-123"
    return record

# Classe (para processors com configuracao)
class EnvironmentProcessor:
    def __init__(self, env):
        self.env = env

    def __call__(self, record):
        record["extra"]["environment"] = self.env
        return record

logger.push_processor(add_request_id)
logger.push_processor(EnvironmentProcessor("production"))
```

O record dict tem a seguinte estrutura:

| Campo | Tipo | Descricao |
|---|---|---|
| `message` | `str` | Mensagem do log |
| `context` | `dict` | Dados do chamador |
| `level` | `int` | Nivel numerico |
| `level_name` | `str` | Nome do nivel |
| `channel` | `str` | Nome do canal |
| `datetime` | `datetime` | Timestamp com timezone |
| `extra` | `dict` | Dados injetados por processors |

## Exemplo completo

```python
from monolog import (
    Logger, StreamHandler, FileHandler, S3Handler, SESHandler,
    DiscordWebhookHandler, JsonFormatter,
    MemoryUsageProcessor, UidProcessor, HostnameProcessor,
)

logger = Logger("api", timezone="America/Sao_Paulo")

# Stdout — tudo
logger.push_handler(StreamHandler(log_level=Logger.DEBUG))

# Arquivo — WARNING+
logger.push_handler(FileHandler("./api.log", log_level=Logger.WARNING))

# S3 — WARNING+ em JSON
s3 = S3Handler(bucket="my-logs", prefix="api", log_level=Logger.WARNING)
logger.push_handler(s3)

# Discord — ERROR+
logger.push_handler(DiscordWebhookHandler(
    webhook_url="https://discord.com/api/webhooks/...",
    log_level=Logger.ERROR,
    username="API Alerts",
))

# SES — CRITICAL+ (para aqui, nao propaga)
logger.push_handler(SESHandler(
    from_email="alerts@myapp.com",
    to_emails=["oncall@myapp.com"],
    log_level=Logger.CRITICAL,
    bubble=False,
))

# Processors
logger.push_processor(MemoryUsageProcessor())
logger.push_processor(UidProcessor())
logger.push_processor(HostnameProcessor())

# Uso
logger.info("Request handled", {"method": "GET", "path": "/users"})
logger.error("Timeout", {"service": "payment-api", "timeout_ms": 5000})
logger.critical("Database down", {"host": "db-01"})
```

## Testes

```bash
uv run pytest tests/ -v
```
