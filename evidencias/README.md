# Evidências do teste local

As capturas foram feitas durante a execução com o ElasticMQ 1.7.1 em Docker. Os arquivos `.log` guardam as saídas completas.

| Captura | Comandos e saídas |
| --- | --- |
| [01 · Fila](01-fila.png) | `docker ps --filter name=rota-vital-mensageria` e `python fila.py criar`. O contêiner aparece em execução e a fila `guias` retorna `VisibilityTimeout=15`. |
| [01b · Um consumidor](01b-um-consumidor.png) | `python consumidor.py C1` e `python produtor.py`. C1 confirma as 20 guias e recebe a mesma mensagem inválida duas vezes. |
| [02 · Divisão e confirmação](02-divisao-e-confirmacao.png) | `python consumidor.py C1`, `python consumidor.py C2`, `python produtor.py` e `python fila.py status`. Os PIDs e totais por consumidor aparecem nos painéis. |
| [03 · Reentrega](03-reentrega.png) | Os consumidores continuam ligados. O mesmo `MessageId` reaparece com `ApproximateReceiveCount=2`, sem confirmação. |

- Primeiro ensaio: [produtor](01-produtor.log), [C1](01-c1.log) e [estado da fila](01-status.log).
- Entre os ensaios: `python fila.py limpar` ([saída](limpeza.log)).
- Segundo ensaio: [produtor](02-produtor.log), [C1](02-c1.log), [C2](02-c2.log) e [estado da fila](02-status.log).
- Ambiente local: [contêiner](docker.log) e [criação da fila](fila.log).
