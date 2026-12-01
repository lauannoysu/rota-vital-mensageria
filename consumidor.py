import argparse
import json
import os
import time
from datetime import datetime

from botocore.exceptions import BotoCoreError, ClientError

from sqs_local import cliente, url_da_fila


def processar(pedido):
    if not isinstance(pedido, dict):
        raise ValueError("pedido deve ser um objeto JSON")

    requisicao_id = pedido.get("requisicaoId")
    if not isinstance(requisicao_id, str) or not requisicao_id.strip():
        raise ValueError("mensagem sem requisicaoId valido")

    # Simula pedidos com duracoes diferentes para mostrar conclusoes fora de ordem.
    duracao = 0.55 if requisicao_id[-1] in "159" else 0.20
    time.sleep(duracao)
    return f"G-{requisicao_id}"


def main():
    parser = argparse.ArgumentParser(description="Processa pedidos de guia.")
    parser.add_argument("nome", help="Identificador que aparece nos logs")
    args = parser.parse_args()
    sqs = cliente()
    url = url_da_fila(sqs)
    identificador = f"{args.nome} pid={os.getpid()}"

    def log(mensagem):
        horario = datetime.now().isoformat(timespec="milliseconds")
        print(f"{horario} [{identificador}] {mensagem}", flush=True)

    log("PRONTO")
    try:
        while True:
            resposta = sqs.receive_message(
                QueueUrl=url,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=2,
                MessageSystemAttributeNames=["ApproximateReceiveCount"],
            )
            for mensagem in resposta.get("Messages", []):
                contador = mensagem["Attributes"]["ApproximateReceiveCount"]
                contexto = f"MessageId={mensagem['MessageId']} ApproximateReceiveCount={contador}"
                try:
                    pedido = json.loads(mensagem["Body"])
                    guia = processar(pedido)
                except ValueError as erro:
                    log(f"FALHA {contexto} | {erro} | sem DeleteMessage")
                    continue

                log(f"PROCESSADA guia={guia} hospital={pedido.get('hospital')} {contexto}")
                try:
                    sqs.delete_message(QueueUrl=url, ReceiptHandle=mensagem["ReceiptHandle"])
                except (BotoCoreError, ClientError) as erro:
                    log(f"ERRO DeleteMessage guia={guia} {contexto} | {erro}")
                else:
                    log(f"ACK DeleteMessage guia={guia} {contexto}")
    except KeyboardInterrupt:
        log("ENCERRADO")


if __name__ == "__main__":
    main()
