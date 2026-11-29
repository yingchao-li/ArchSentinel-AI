def publish_with_retry(client, event):
    while True:
        try:
            return client.publish(event)
        except TimeoutError:
            continue
