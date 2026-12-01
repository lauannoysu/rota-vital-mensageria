
# HemoBit - Mensageria para guias de transporte

Atividade Individual 2 de Infraestrutura de Software - ADS, CESAR School.

## Sobre o projeto

O HemoBit é um projeto desenvolvido pelo meu grupo para o cenário Rota Vital, no qual hospitais podem solicitar hemocomponentes e acompanhar seus pedidos.

Na Atividade 1, utilizei esse projeto como base para criar uma função que recebe os dados de uma solicitação e gera uma guia de transporte com as informações das bolsas reservadas.

- [Projeto HemoBit](https://github.com/brenocrruz/projeto-hemobit)
- [Minha Atividade 1](https://github.com/lauannoysu/hemobit-serverless)

Nesta segunda atividade, a ideia foi testar como a geração dessas guias funcionaria utilizando uma fila de mensagens. Usei dados fictícios e simulei a geração das guias no consumidor.

Fiz dois testes, um com apenas um consumidor e outro com dois consumidores funcionando ao mesmo tempo. Também enviei um pedido inválido para entender o que acontece quando uma mensagem não consegue ser processada.

## Como executar

Para a atividade, utilizei o ElasticMQ 1.7.1 com Docker, Python 3.12 ou superior e a biblioteca boto3.

Os comandos abaixo funcionam no PowerShell. A fila funciona localmente na porta 9324 e as credenciais utilizadas no código são fictícias.

Na raiz do repositório, execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker run --detach --rm --name rota-vital-mensageria -p 127.0.0.1:9324:9324 softwaremill/elasticmq-native:1.7.1
docker ps --filter name=rota-vital-mensageria
.\.venv\Scripts\python.exe fila.py criar
```

Esses comandos criam o ambiente virtual, instalam as dependências, iniciam o contêiner e criam a fila `guias`, com um `VisibilityTimeout` de 15 segundos.

O produtor envia 21 mensagens, sendo 20 pedidos válidos de geração de guia e um pedido inválido que contém apenas a informação do hospital.

### Teste com um consumidor

Em um terminal, execute:

```powershell
.\.venv\Scripts\python.exe consumidor.py C1
```

Em outro terminal, execute o produtor:

```powershell
.\.venv\Scripts\python.exe produtor.py
```

Aguarde o processamento das 20 mensagens válidas e observe as duas tentativas de processamento da mensagem inválida.

Depois, encerre o consumidor com Ctrl+C e limpe a fila antes de começar o próximo teste:

```powershell
.\.venv\Scripts\python.exe fila.py limpar
```

### Teste com dois consumidores

Abra dois terminais e execute um consumidor em cada:

```powershell
.\.venv\Scripts\python.exe consumidor.py C1
```

```powershell
.\.venv\Scripts\python.exe consumidor.py C2
```

Quando os dois mostrarem `PRONTO`, execute novamente o produtor em outro terminal:

```powershell
.\.venv\Scripts\python.exe produtor.py
```

Nos logs, é possível acompanhar quais mensagens cada consumidor processou e confirmou através de `ACK DeleteMessage`.

Para consultar o estado da fila:

```powershell
.\.venv\Scripts\python.exe fila.py status
```

Ao finalizar os testes, encerre os consumidores com Ctrl+C e pare o contêiner:

```powershell
docker stop rota-vital-mensageria
```

Cada chamada de `ReceiveMessage` recebe até uma mensagem. Para simular a geração das guias, utilizei tempos de processamento de 0,20 ou 0,55 segundos. Isso ajuda a visualizar melhor a divisão do trabalho entre os consumidores.

Depois de processar uma mensagem com sucesso, o consumidor utiliza o `DeleteMessage` com o `ReceiptHandle` correspondente para removê-la da fila.

## Resultados dos testes

| Teste | Mensagens confirmadas | Tempo para reentrega da mensagem inválida |
| --- | --- | --- |
| Um consumidor | C1: 20 | 15,017 s |
| Dois consumidores | C1: 13 e C2: 7 | 15,022 s |

Nos dois testes, foram enviadas 21 mensagens. As 20 mensagens válidas foram processadas e removidas da fila, enquanto a mensagem inválida voltou a ser recebida depois de aproximadamente 15 segundos.

Ao consultar o estado da fila depois das confirmações, havia 0 mensagens disponíveis e 1 mensagem invisível, que era justamente o pedido inválido.

No segundo teste, observei que a mensagem inválida voltou com o mesmo `MessageId` (`5ad6dbe7-5776-495e-a236-d6e511365652`) e que o `ApproximateReceiveCount` passou de 1 para 2. Isso mostra que a mesma mensagem estava sendo entregue novamente.

Outra coisa que observei no teste com dois consumidores foi que as mensagens não terminaram de ser processadas na mesma ordem em que foram enviadas. As primeiras confirmações aconteceram na seguinte ordem:

`R-002`, `R-003`, `R-001`, `R-004`, `R-006`, `R-007`.

Isso aconteceu porque os consumidores estavam trabalhando ao mesmo tempo e as mensagens tinham tempos de processamento diferentes.

Os logs e as capturas dos testes estão disponíveis na pasta [evidencias/](evidencias/).

A [gravação da demonstração](https://github.com/lauannoysu/rota-vital-mensageria/releases/tag/v1.0.0) está disponível na release do GitHub.

## Perguntas da atividade

### 1. Por que apagar só depois de processar?

Porque, se a mensagem for apagada antes de ser processada e acontecer algum erro, o pedido pode ser perdido.

No caso do HemoBit, se o consumidor apagar a mensagem e parar de funcionar antes de gerar a guia, outro consumidor não conseguirá recuperar aquele pedido.

Por isso, a mensagem só deve ser apagada depois que o processamento terminar com sucesso.

### 2. Como o trabalho se dividiu e o que aconteceu com a ordem?

No teste com dois consumidores, o C1 processou 13 mensagens e o C2 processou 7.

Também percebi que a ordem das confirmações foi diferente da ordem de envio. A solicitação `R-003`, por exemplo, foi confirmada antes da `R-001`.

Nas filas Standard do Amazon SQS, não existe uma garantia de que as mensagens serão entregues exatamente na ordem em que foram enviadas. Além disso, quando temos mais de um consumidor, uma mensagem pode terminar de ser processada antes de outra.

Referência: [Filas Standard do Amazon SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html).

### 3. Como lidar com entregas duplicadas?

Uma forma de resolver esse problema é utilizando a idempotência, ou seja, garantir que processar o mesmo pedido mais de uma vez não gere resultados duplicados.

No HemoBit, eu utilizaria o `requisicaoId` como um identificador único no banco de dados. Dessa forma, o banco impediria a criação de duas guias para a mesma solicitação.

Se o consumidor gerar a guia, mas falhar antes de confirmar a mensagem, na próxima tentativa ele poderá recuperar a guia que já existe e confirmar o processamento.

Nesta atividade, a geração das guias foi apenas simulada, sem utilizar um banco de dados.

### 4. Como funcionaram o visibility timeout e a DLQ?

O visibility timeout é o tempo em que uma mensagem fica invisível para os outros consumidores depois de ser recebida.

No teste, esse tempo foi configurado para 15 segundos. Como o pedido inválido não foi processado com sucesso e não recebeu o `DeleteMessage`, ele voltou para a fila depois desse tempo.

Consegui identificar isso pelo `MessageId`, que continuou o mesmo, e pelo contador de recebimentos, que passou de 1 para 2.

Já a DLQ (Dead Letter Queue) é uma fila separada que recebe mensagens que ultrapassaram um limite de tentativas de processamento. Ela serve para evitar que uma mensagem com problema fique sendo processada várias vezes sem sucesso, permitindo analisar o erro posteriormente.

Referências:

- [Visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [Dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)

### 5. Qual a diferença para o hospital no HemoBit?

Sem a fila, o hospital precisaria esperar a geração da guia terminar para receber uma resposta.

Com a fila, o sistema poderia informar que o pedido foi recebido e continuar processando a solicitação em segundo plano. O hospital poderia acompanhar o status do pedido e consultar a guia quando ela estivesse pronta.

Isso ajudaria principalmente em momentos com muitos pedidos acontecendo ao mesmo tempo, além de permitir novas tentativas caso algum processamento falhe.

Por outro lado, seria necessário controlar o status das solicitações, evitar a geração de guias duplicadas e informar ao hospital caso algum pedido não consiga ser processado.

## Uso de IA

Utilizei o Codex (OpenAI) como ferramenta de apoio na implementação dos scripts, na execução dos testes e na verificação dos logs.
