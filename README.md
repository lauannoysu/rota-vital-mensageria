# HemoBit · Mensageria para guias de transporte

Atividade Individual 2 de Infraestrutura de Software, ADS, CESAR School.

No HemoBit, o projeto do meu grupo para o cenário Rota Vital, o hospital solicita hemocomponentes e pode acompanhar o pedido. Na Atividade 1, usei esse cenário para montar uma função que recebe os dados da solicitação, incluindo as bolsas reservadas, e gera uma guia didática de transporte. [Projeto HemoBit](https://github.com/brenocrruz/projeto-hemobit) · [Minha Atividade 1](https://github.com/lauannoysu/hemobit-serverless)

Nesta atividade, quis ver como a emissão poderia funcionar se os pedidos entrassem em uma fila. Usei dados fictícios e simulei a geração da guia no próprio consumidor. Rodei o produtor com um consumidor e depois com dois para observar como eles confirmavam os pedidos, dividiam o trabalho e recebiam de novo uma mensagem que falhou.

## Como executar

O caminho escolhido foi **ElasticMQ 1.7.1 em Docker**, com Python 3.12 ou superior e boto3. Todos os comandos abaixo funcionam no PowerShell. O serviço só fica exposto na porta 9324 do próprio computador e o código usa credenciais fictícias.

Na raiz do repositório, instale a dependência e inicie o contêiner:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker run --detach --rm --name rota-vital-mensageria -p 127.0.0.1:9324:9324 softwaremill/elasticmq-native:1.7.1
docker ps --filter name=rota-vital-mensageria
.\.venv\Scripts\python.exe fila.py criar
```

A criação deve imprimir a URL da fila `guias`, `VisibilityTimeout=15` e as contagens iniciais. O produtor publica 20 pedidos fictícios de emissão de guia com `requisicaoId` e um pedido inválido que contém só o hospital.

1. No primeiro ensaio, rode `.\.venv\Scripts\python.exe consumidor.py C1` em um terminal e `.\.venv\Scripts\python.exe produtor.py` em outro. Aguarde as 20 confirmações e duas entregas do mesmo pedido inválido.
2. Pare o consumidor com **Ctrl+C**. Limpe a fila local com `.\.venv\Scripts\python.exe fila.py limpar` para remover a mensagem inválida do primeiro ensaio.
3. No segundo ensaio, rode `.\.venv\Scripts\python.exe consumidor.py C1` e `.\.venv\Scripts\python.exe consumidor.py C2` em terminais separados. Quando os dois mostrarem `PRONTO`, rode o produtor novamente.
4. Observe `PROCESSADA` seguida de `ACK DeleteMessage` para cada guia. Compare o campo `MessageId` e o `ApproximateReceiveCount` das falhas. Para consultar os contadores da fila, use `.\.venv\Scripts\python.exe fila.py status`.
5. Pare os consumidores com **Ctrl+C** e execute `docker stop rota-vital-mensageria` para encerrar e remover o contêiner do laboratório.

Cada chamada a `ReceiveMessage` recebe até uma mensagem. O consumidor simula a emissão com tempos de 0,20 s ou 0,55 s para deixar visível o efeito do processamento concorrente. Ele confirma com `DeleteMessage` usando o `ReceiptHandle` da entrega que processou.

## Resultados observados

| Ensaio | Confirmações | Reentrega do pedido inválido |
| --- | --- | --- |
| Um consumidor | C1 (PID 14200) confirmou as 20 guias em sequência | 15,017 s entre as tentativas 1 e 2 |
| Dois consumidores | C1 (PID 5380) confirmou 13 e C2 (PID 1912) confirmou 7 | 15,022 s entre as tentativas 1 e 2 |

Cada ensaio começou com 21 mensagens novas. Depois das 20 confirmações, a consulta mostrou **0 mensagens disponíveis e 1 invisível**, o pedido inválido. No segundo ensaio, ele voltou com o mesmo `MessageId` (`5ad6dbe7-5776-495e-a236-d6e511365652`) e `ApproximateReceiveCount` passou de 1 para 2. Os registros mostram confirmação de todas as guias válidas e nenhuma chamada a `DeleteMessage` para o pedido inválido.

No segundo ensaio, as primeiras confirmações foram `R-002`, `R-003`, `R-001`, `R-004`, `R-006`, `R-007`. Essa sequência mede o término do processamento em paralelo.

Os logs completos e a legenda das capturas estão em [evidencias/](evidencias/). A [gravação da demonstração](https://github.com/lauannoysu/rota-vital-mensageria/releases/tag/v1.0.0) está na release do GitHub.

## Perguntas da atividade

1. **Por que apagar só depois de processar?** Apagar confirma à fila que o pedido terminou. Se o consumidor apagasse primeiro e caísse antes de gerar a guia, o pedido já teria saído da fila e outro consumidor perderia a chance de processá-lo.
2. **Como o trabalho se dividiu e o que aconteceu com a ordem?** C1 confirmou 13 guias e C2 confirmou 7. A sequência de confirmações ficou fora da ordem de envio. Por exemplo, `R-003` foi confirmado antes de `R-001`. Em uma fila Standard do Amazon SQS a ordem é mantida por melhor esforço. Uma entrega pode chegar fora de ordem e consumidores em paralelo também podem concluir em ordem diferente da publicação. [Filas Standard do Amazon SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html)
3. **Como lidar com entregas duplicadas?** O processamento precisa ser idempotente. Em produção eu salvaria a guia com uma restrição de unicidade para `requisicaoId` e usaria uma inserção atômica que retornasse a guia já existente em caso de conflito. Se o processo cair depois de gravar a guia e antes de confirmar, a nova entrega pode recuperar a mesma guia e confirmar a mensagem. Neste laboratório a emissão é simulada e não há persistência.
4. **Como funcionaram o visibility timeout e a DLQ?** Depois de ser recebido, o pedido fica temporariamente invisível. O inválido ficou sem `DeleteMessage`, voltou depois de aproximadamente 15 s com o mesmo `MessageId` e o contador passou de 1 para 2. Uma DLQ recebe mensagens que excederam o limite configurado de tentativas, para investigação ou reprocessamento. [Visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html) · [Dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
5. **Qual a diferença para o hospital no HemoBit?** Se a emissão fosse síncrona, o hospital esperaria a guia ficar pronta e receberia a guia ou o erro na mesma resposta. Com a fila, o HemoBit poderia confirmar que aceitou o pedido e mostrar o andamento na consulta da solicitação. Isso ajudaria a lidar com picos de pedidos e a repetir tentativas após falhas. Em troca, o hospital teria de consultar a guia depois, e o HemoBit precisaria registrar o andamento, evitar guias duplicadas e avisar quando uma falha fosse definitiva.

## Uso de IA

O Codex (OpenAI) foi usado para implementar os scripts, preparar o README, executar a demonstração, verificar os logs e gravar a janela da execução. A validação foi feita com o contêiner real do ElasticMQ, conferindo o timeout configurado, a sequência de processamento e confirmação das 20 guias em cada ensaio, a participação de dois PIDs e o mesmo `MessageId` inválido em duas tentativas. As capturas e os logs foram extraídos da execução local.
