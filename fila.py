import argparse

from sqs_local import QUEUE_NAME, VISIBILITY_TIMEOUT, cliente, url_da_fila


def main():
    parser = argparse.ArgumentParser(description="Gerencia a fila local de guias.")
    parser.add_argument("acao", choices=("criar", "status", "limpar"))
    args = parser.parse_args()
    sqs = cliente()

    if args.acao == "criar":
        url = sqs.create_queue(
            QueueName=QUEUE_NAME,
            Attributes={"VisibilityTimeout": str(VISIBILITY_TIMEOUT)},
        )["QueueUrl"]
    else:
        url = url_da_fila(sqs)

    if args.acao == "limpar":
        sqs.purge_queue(QueueUrl=url)
        print("PurgeQueue OK. Mensagens removidas da fila local.")

    atributos = sqs.get_queue_attributes(
        QueueUrl=url,
        AttributeNames=[
            "VisibilityTimeout",
            "ApproximateNumberOfMessages",
            "ApproximateNumberOfMessagesNotVisible",
        ],
    )["Attributes"]
    print(f"QueueUrl={url}")
    for nome, valor in atributos.items():
        print(f"{nome}={valor}")


if __name__ == "__main__":
    main()
