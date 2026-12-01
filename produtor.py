import json

from sqs_local import cliente, url_da_fila


def main():
    sqs = cliente()
    url = url_da_fila(sqs)

    for numero in range(1, 21):
        pedido = {"requisicaoId": f"R-{numero:03d}", "hospital": "H-Recife"}
        resposta = sqs.send_message(QueueUrl=url, MessageBody=json.dumps(pedido))
        print(f"ENVIADA {pedido['requisicaoId']} MessageId={resposta['MessageId']}")

    invalida = {"hospital": "H-Recife"}
    resposta = sqs.send_message(QueueUrl=url, MessageBody=json.dumps(invalida))
    print(f"ENVIADA INVALIDA MessageId={resposta['MessageId']}")
    print("21 mensagens enviadas (20 validas + 1 invalida).")


if __name__ == "__main__":
    main()
